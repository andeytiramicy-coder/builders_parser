import asyncio
import random
import re
from urllib.parse import quote
from playwright.async_api import async_playwright, Page, Response
from config import (
    MAX_DELAY_SEC,
    MIN_DELAY_SEC,
    SEARCH_TAGS,
    SESSION_BATCH_SIZE,
    SESSION_BREAK_SEC,
    TARGETS_2GIS,
)
from storage import init_db, is_search_done, mark_search_done, save_company

def _normalize_phone(raw: str, prefix: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        return ""
    if prefix == "+7" and len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    if not digits.startswith(prefix.lstrip("+")):
        return f"+{digits}" if len(digits) >= 10 else ""
    return f"+{digits}"

def _extract_contacts(item: dict, prefix: str) -> tuple[list[str], list[str], str, list[str], list[str], list[str]]:
    phones: list[str] = []
    messengers: list[str] = []
    emails: list[str] = []
    telegrams: list[str] = []
    whatsapps: list[str] = []
    website = ""

    for group in item.get("contact_groups") or []:
        for contact in group.get("contacts") or []:
            ctype = (contact.get("type") or "").lower()
            val = (contact.get("value") or "").strip()
            url = (contact.get("url") or "").strip()
            link = url or val
            low = link.lower()

            if ctype == "phone":
                norm = _normalize_phone(val, prefix)
                if norm and norm not in phones:
                    phones.append(norm)
            elif ctype == "email" or ("@" in val and "." in val and "http" not in low):
                em = val.lower()
                if em not in emails:
                    emails.append(em)
            elif ctype == "telegram" or "t.me/" in low or "telegram.me/" in low:
                if link and link not in telegrams:
                    telegrams.append(link)
                if link and link not in messengers:
                    messengers.append(link)
            elif ctype == "whatsapp" or "wa.me/" in low or "whatsapp.com" in low:
                if link and link not in whatsapps:
                    whatsapps.append(link)
                if link and link not in messengers:
                    messengers.append(link)
            elif ctype in ("viber", "vk", "instagram"):
                if link and link not in messengers:
                    messengers.append(link)
            elif ctype == "website" and not website:
                website = link
    return phones, messengers, website, emails, telegrams, whatsapps

def _parse_api_payload(payload: dict, domain: str, region: str, city: str, prefix: str) -> int:
    result = payload.get("result") or {}
    items = result.get("items") or []
    added = 0
    for item in items:
        org_id = str(item.get("id") or "").split("_")[0]
        name = (item.get("name") or "").strip()
        if not org_id or not name:
            continue
        rubrics = [r.get("name", "") for r in (item.get("rubrics") or []) if r.get("name")]
        phones, messengers, website, emails, telegrams, whatsapps = _extract_contacts(item, prefix)
        address = (item.get("address_name") or item.get("full_address_name") or "").strip()
        record = {
            "url": f"https://{domain}/firm/{org_id}",
            "source": "2gis",
            "region": region,
            "city": city,
            "name": name,
            "category": ", ".join(rubrics),
            "phones": phones,
            "messengers": messengers,
            "website": website,
            "email": emails,
            "telegram": telegrams,
            "whatsapp": whatsapps,
            "address": address,
        }
        if save_company(record):
            added += 1
    return added

async def _scroll_results(page: Page, max_pages: int = 8) -> None:
    for _ in range(max_pages):
        await asyncio.sleep(random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC))
        await page.mouse.wheel(0, 1400)
        next_btn = page.locator("div._n5hmn94, a[aria-label*='Вперёд'], svg[data-icon='arrow-right']").first
        if await next_btn.count() > 0:
            try:
                await next_btn.click(timeout=3000)
            except Exception:
                break
        else:
            break

async def run_2gis_parser(headless: bool = False) -> None:
    init_db()
    total_saved = 0
    batch_counter = 0

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=headless)
        context = await browser.new_context(viewport={"width": 1366, "height": 860}, locale="ru-RU")
        page = await context.new_page()

        current_meta = {"domain": "", "region": "", "city": "", "prefix": "+7"}

        async def handle_response(resp: Response) -> None:
            nonlocal total_saved, batch_counter
            if "catalog.api.2gis" not in resp.url or "/items" not in resp.url:
                return
            try:
                data = await resp.json()
                added = _parse_api_payload(
                    data,
                    current_meta["domain"],
                    current_meta["region"],
                    current_meta["city"],
                    current_meta["prefix"],
                )
                if added:
                    total_saved += added
                    batch_counter += added
                    print(f"[2ГИС] +{added} нов. ({current_meta['city']}) | Всего: {total_saved}", flush=True)
            except Exception:
                pass

        page.on("response", handle_response)

        for region, info in TARGETS_2GIS.items():
            domain = info["domain"]
            prefix = info["phone_prefix"]
            for city in info["cities"]:
                for tag in SEARCH_TAGS:
                    if is_search_done("2gis", city, tag):
                        print(f"[Пропуск] Уже собрано: {city} -> '{tag}'", flush=True)
                        continue
                    current_meta = {"domain": domain, "region": region, "city": city, "prefix": prefix}
                    query = quote(f"{city} {tag}")
                    search_url = f"https://{domain}/search/{query}"
                    print(f"[2ГИС] Поиск: {region} -> {city} -> '{tag}'", flush=True)
                    try:
                        await page.goto(search_url, wait_until="domcontentloaded", timeout=45000)
                        await _scroll_results(page, max_pages=6)
                        mark_search_done("2gis", city, tag)
                    except Exception as e:
                        print(f"[2ГИС] Ошибка на {city} ({tag}): {e}", flush=True)

                    if batch_counter >= SESSION_BATCH_SIZE:
                        pause = random.uniform(*SESSION_BREAK_SEC)
                        print(f"[2ГИС] Пауза серии {int(pause)} сек...", flush=True)
                        batch_counter = 0
                        await asyncio.sleep(pause)
                    else:
                        await asyncio.sleep(random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC))

        await browser.close()
    print(f"[2ГИС] Сбор завершён. Новых записей: {total_saved}", flush=True)

if __name__ == "__main__":
    asyncio.run(run_2gis_parser(headless=False))
