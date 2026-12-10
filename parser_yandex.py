import asyncio
import random
import re
from urllib.parse import quote
from playwright.async_api import async_playwright, Page, Response
from config import (
    CHROME_PROFILE_DIR,
    MAX_DELAY_SEC,
    MIN_DELAY_SEC,
    SEARCH_TAGS,
    TARGETS_YANDEX,
)
from storage import init_db, save_company

try:
    import winsound
except ImportError:
    winsound = None


def _beep() -> None:
    if winsound:
        try:
            winsound.Beep(900, 600)
        except Exception:
            pass


def _norm_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    return f"+{digits}" if len(digits) >= 10 else ""


def _walk_items(node, out: list[dict]) -> None:
    if isinstance(node, dict):
        if ("title" in node or "name" in node) and (
            "phones" in node or "address" in node or "categories" in node or "oid" in node or "id" in node
        ):
            out.append(node)
        for v in node.values():
            _walk_items(v, out)
    elif isinstance(node, list):
        for el in node:
            _walk_items(el, out)


def _extract_from_json(payload: dict, region: str, city: str) -> int:
    candidates: list[dict] = []
    _walk_items(payload, candidates)
    added = 0
    for item in candidates:
        oid = str(item.get("oid") or item.get("id") or "").strip()
        name = str(item.get("title") or item.get("name") or "").strip()
        if not oid or not name or not oid.isdigit():
            continue

        phones: list[str] = []
        for p in item.get("phones") or []:
            val = p.get("formatted") or p.get("number") or p.get("value") or (p if isinstance(p, str) else "")
            norm = _norm_phone(str(val))
            if norm and norm not in phones:
                phones.append(norm)

        messengers: list[str] = []
        telegrams: list[str] = []
        whatsapps: list[str] = []
        emails: list[str] = []
        website = ""
        for link in item.get("links") or item.get("urls") or []:
            href = link.get("href") or link.get("url") or (link if isinstance(link, str) else "")
            href = str(href).strip()
            low = href.lower()
            if "t.me/" in low or "telegram.me/" in low:
                if href not in telegrams:
                    telegrams.append(href)
                if href not in messengers:
                    messengers.append(href)
            elif "wa.me/" in low or "whatsapp.com" in low:
                if href not in whatsapps:
                    whatsapps.append(href)
                if href not in messengers:
                    messengers.append(href)
            elif "viber" in low:
                if href not in messengers:
                    messengers.append(href)
            elif low.startswith("mailto:"):
                em = low.replace("mailto:", "").strip()
                if em and em not in emails:
                    emails.append(em)
            elif href.startswith("http") and "yandex." not in low and not website:
                website = href

        cats = [
            c.get("name", "") if isinstance(c, dict) else str(c)
            for c in (item.get("categories") or [])
        ]
        cats = [c for c in cats if c]
        addr = item.get("address")
        if isinstance(addr, dict):
            addr = addr.get("formatted") or addr.get("name") or ""

        rec = {
            "url": f"https://yandex.ru{oid}/",
            "source": "yandex",
            "region": region,
            "city": city,
            "name": name,
            "category": ", ".join(cats),
            "phones": phones,
            "messengers": messengers,
            "website": website,
            "email": emails,
            "telegram": telegrams,
            "whatsapp": whatsapps,
            "address": str(addr or "").strip(),
        }
        if save_company(rec):
            added += 1
    return added


async def _wait_if_captcha(page: Page) -> None:
    while True:
        url = page.url.lower()
        has_captcha = "showcaptcha" in url or await page.locator("form[action*='checkcaptcha'], .SmartCaptcha").count() > 0
        if not has_captcha:
            return
        print("⚠️ [Яндекс] Обнаружена SmartCaptcha! Решите её вручную в окне браузера...")
        _beep()
        await asyncio.sleep(5)


async def run_yandex_parser() -> None:
    init_db()
    CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    total_saved = 0
    meta = {"region": "", "city": ""}

    async with async_playwright() as pw:
        context = await pw.chromium.launch_persistent_context(
            user_data_dir=str(CHROME_PROFILE_DIR),
            headless=False,
            viewport={"width": 1366, "height": 860},
            locale="ru-RU",
        )
        page = context.pages[0] if context.pages else await context.new_page()

        async def on_response(resp: Response) -> None:
            nonlocal total_saved
            if "yandex." not in resp.url or "search" not in resp.url:
                return
            ct = (resp.headers.get("content-type") or "").lower()
            if "json" not in ct:
                return
            try:
                data = await resp.json()
                added = _extract_from_json(data, meta["region"], meta["city"])
                if added:
                    total_saved += added
                    print(f"[Яндекс] +{added} нов. ({meta['city']}) | Всего: {total_saved}")
            except Exception:
                pass

        page.on("response", on_response)

        for region, cities in TARGETS_YANDEX.items():
            for city in cities:
                for tag in SEARCH_TAGS:
                    meta = {"region": region, "city": city}
                    url = f"https://yandex.ru{quote(f'{city} {tag}')}"
                    print(f"[Яндекс] Поиск: {region} -> {city} -> '{tag}'")
                    try:
                        await page.goto(url, wait_until="domcontentloaded", timeout=45000)
                        await _wait_if_captcha(page)
                        for _ in range(5):
                            await asyncio.sleep(random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC))
                            await _wait_if_captcha(page)
                            await page.mouse.move(320, 450)
                            await page.mouse.wheel(0, 1600)
                    except Exception as e:
                        print(f"[Яндекс] Ошибка на {city} ({tag}): {e}")
                    await asyncio.sleep(random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC))

        await context.close()
    print(f"[Яндекс] Сбор завершён. Новых записей: {total_saved}")


if __name__ == "__main__":
    asyncio.run(run_yandex_parser())
