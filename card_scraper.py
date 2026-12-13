import asyncio
import json
import re
import sqlite3
from pathlib import Path
from playwright.async_api import async_playwright
from live_logger import log_event

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,10}")
TG_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/([a-zA-Z0-9_]{3,32})", re.I)
TG_DOMAIN_RE = re.compile(r"tg://resolve\?domain=([a-zA-Z0-9_]{3,32})", re.I)
TG_AT_RE = re.compile(r"(?:telegram|телеграм|тг)[^a-zA-Z0-9_@]{0,15}@([a-zA-Z0-9_]{4,32})", re.I)
WA_RE = re.compile(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com/send\?phone=|whatsapp\.com)/?([0-9+]{7,20})", re.I)
PHONE_RE = re.compile(r"(?:\+7|\+998|\+996|8)[\s\-\(\)‒–—]*\d{2,3}[\s\-\(\)‒–—]*\d{2,3}[\s\-‒–—]*\d{2}[\s\-‒–—]*\d{2}")
SITE_RE = re.compile(r"(?:https?://|www\.)?[a-zA-Z0-9][a-zA-Z0-9-]{1,40}\.(?:kz|ru|uz|kg|com|org|net|group)(?:/[^\s\"'<>\\]*)?", re.I)

BAD_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".woff", ".woff2", ".ttf", ".css", ".js", ".ico", ".json", ".xml")
BAD_TG = {"share", "joinchat", "s", "iv", "proxy", "socks", "addstickers", "2gis", "yandex"}
SKIP_DOMAINS = (
    "2gis.", "yandex.", "ya.ru", "google.", "gstatic.", "yastatic.", "vk.com",
    "instagram.com", "facebook.com", "youtube.com", "youtu.be", "apple.com",
    "play.google", "t.me", "telegram.me", "wa.me", "whatsapp.com", "viber.com",
    "w3.org", "schema.org", "gmail.com", "mail.ru", "list.ru", "bk.ru", "inbox.ru",
)

def extract_contacts(text: str) -> dict[str, str]:
    emails = list(dict.fromkeys(
        m.lower() for m in EMAIL_RE.findall(text)
        if not any(m.lower().endswith(e) for e in BAD_EXT) and not any(k in m.lower() for k in ("2gis", "yandex", "example", "sentry", "wix"))
    ))
    raw_tgs = TG_RE.findall(text) + TG_DOMAIN_RE.findall(text) + TG_AT_RE.findall(text)
    tgs = list(dict.fromkeys(f"https://t.me{h}" for h in raw_tgs if h.lower() not in BAD_TG))
    was = list(dict.fromkeys(
        f"https://wa.me{re.sub(r'[^0-9]', '', p)}" for p in WA_RE.findall(text) if len(re.sub(r"[^0-9]", "", p)) >= 8
    ))
    phones = list(dict.fromkeys(
        "+" + re.sub(r"[^0-9]", "", p) for p in PHONE_RE.findall(text) if len(re.sub(r"[^0-9]", "", p)) >= 10
    ))
    website = ""
    for raw in SITE_RE.findall(text):
        u = raw.rstrip("/.,;)")
        if "@" in u or any(b in u.lower() for b in SKIP_DOMAINS) or any(u.lower().endswith(e) for e in BAD_EXT):
            continue
        website = u if u.startswith(("http://", "https://")) else "https://" + u
        break
    return {
        "website": website,
        "email": ", ".join(emails[:3]),
        "telegram": ", ".join(tgs[:2]),
        "whatsapp": ", ".join(was[:2]),
        "phones": ", ".join(phones[:3]),
    }

async def enrich_cards_playwright(
    db_path: Path, table: str, pk_col: str, site_col: str, card_rows: list[tuple[int, str]], tabs: int = 3
) -> int:
    total = len(card_rows)
    if not total:
        return 0
    log_event("КАРТОЧКИ", "ПРОГРЕСС", f"Открытие {total} карточек в браузере (вкладок: {tabs})...")
    queue: asyncio.Queue[tuple[int, str]] = asyncio.Queue()
    for item in card_rows:
        queue.put_nowait(item)
    con = sqlite3.connect(str(db_path))
    state = {"done": 0, "updated": 0}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1280, "height": 800}, locale="ru-RU")

        async def worker() -> None:
            page = await context.new_page()
            while not queue.empty():
                try:
                    rid, url = queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
                blobs: list[str] = []

                async def on_resp(resp) -> None:
                    if ("catalog.api.2gis" in resp.url or "yandex." in resp.url) and "json" in (resp.headers.get("content-type") or "").lower():
                        try:
                            blobs.append(json.dumps(await resp.json(), ensure_ascii=False))
                        except Exception:
                            pass

                page.on("response", on_resp)
                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=25000)
                    for btn_txt in ("Показать телефон", "Показать контакты", "Показать ещё"):
                        try:
                            await page.locator(f"text={btn_txt}").first.click(timeout=1200)
                        except Exception:
                            pass
                    await page.wait_for_timeout(2000)
                    hrefs = await page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
                    raw_html = await page.content()
                    res = extract_contacts("\n".join(hrefs) + "\n" + await page.inner_text("body") + "\n" + raw_html + "\n" + "\n".join(blobs))
                except Exception:
                    res = {"website": "", "email": "", "telegram": "", "whatsapp": "", "phones": ""}
                finally:
                    page.remove_listener("response", on_resp)

                state["done"] += 1
                found_parts = [f"{k}={v}" for k, v in res.items() if v]
                if found_parts:
                    con.execute(
                        f"UPDATE {table} SET {site_col}=CASE WHEN COALESCE({site_col},'')='' THEN ? ELSE {site_col} END, "
                        f"email=CASE WHEN COALESCE(email,'')='' THEN ? ELSE email END, "
                        f"telegram=CASE WHEN COALESCE(telegram,'')='' THEN ? ELSE telegram END, "
                        f"whatsapp=CASE WHEN COALESCE(whatsapp,'')='' THEN ? ELSE whatsapp END, "
                        f"phones=CASE WHEN COALESCE(phones,'')='' THEN ? ELSE phones END WHERE {pk_col}=?",
                        (res["website"], res["email"], res["telegram"], res["whatsapp"], res["phones"], rid),
                    )
                    state["updated"] += 1
                    log_event("КАРТОЧКИ", "УСПЕХ", f"[{state['done']}/{total}] {url} -> {', '.join(found_parts)}")
                else:
                    log_event("КАРТОЧКИ", "ПРОГРЕСС", f"[{state['done']}/{total}] {url} -> контактов не найдено")
                if state["done"] % 5 == 0 or state["done"] == total:
                    con.commit()
            await page.close()

        await asyncio.gather(*(worker() for _ in range(tabs)))
        await browser.close()
    con.commit()
    con.close()
    return state["updated"]
