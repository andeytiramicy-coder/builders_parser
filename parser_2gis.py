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
    phones, messengers, emails, telegrams, whatsapps = [], [], [], [], []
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
                if val.lower() not in emails:
                    emails.append(val.lower())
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
            elif ctype in ("viber", "vk", "instagram") and link and link not in messengers:
                messengers.append(link)
            elif ctype == "website" and not website:
                website = link
    return phones, messengers, website, emails, telegrams, whatsapps


def _parse_api_payload(payload: dict, domain: str, region: str, city: str, prefix: str) -> int:
    items = (payload.get("result") or {}).get("items") or []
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


async def _scroll_results(page: Page, city: str, tag: str, max_pages: int = 6) -> None:
    for page_idx in range(1, max_pages + 1):
        wait_s = random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC)
        print(f"  [Стр. {page_idx}/{max_pages}] {city} ('{tag}') — загрузка и пауза {wait_s:.1f}с...", flush=True)
        await asyncio.sleep(wait_s)
        await page.mouse.wheel(0, 1400)
        next_btn = page.locator("div._n5hmn94, a[aria-label*='Вперёд'], svg[data-icon='arrow-right']").first
        if await next_btn.count() > 0:
            try:
                await next_btn.click(timeout=3000)
            except Exception:
                print(f"  [Стр. {page_idx}/{max_pages}] Кнопка следующей страницы недоступна, завершаю тег.", flush=True)
                break
        else:
            print(f"  [Стр. {page_idx}/{max_pages}] Последняя страница выдачи достигнута.", flush=True)
            break


async def _sleep_with_countdown(total_sec: int) -> None:
    remaining = total_sec
    while remaining > 0:
        print(f"[Пауза анти-бан] Осталось {remaining} сек до продолжения...", flush=True)
        step = min(30, remaining)
        await asyncio.sleep(step)
        remaining -= step


async def run_2gis_parser(headless: bool = False) -> None:
    init_db()
    total_saved = 0
    batch_counter = 0
    all_cities = [(reg, info["domain"], info["phone_prefix"], c) for reg, info in TARGETS_2GIS.items() for c in info["cities"]]
    total_cities = len(all_cities)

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
                    data, current_meta["domain"], current_meta["region"], current_meta["city"], current_meta["prefix"]
                )
                total_saved += added
                batch_counter += added
                print(f"  [API 2ГИС] +{added} нов. карточек ({current_meta['city']}) | Всего новых за сессию: {total_saved}", flush=True)
            except Exception:
                pass

        page.on("response", handle_response)

        for c_idx, (region, domain, prefix, city) in enumerate(all_cities, 1):
            pending = [t for t in SEARCH_TAGS if not is_search_done("2gis", city.strip(), t.strip())]
            if not pending:
                print(f"[Город {c_idx}/{total_cities}] {city} — уже пройден ({len(SEARCH_TAGS)} тегов).", flush=True)
                continue
            for t_idx, tag in enumerate(pending, 1):
                actual_domain = "2gis.ru" if domain == "2gis.uz" else domain
                current_meta = {"domain": actual_domain, "region": region, "city": city, "prefix": prefix}
                search_url = f"https://{actual_domain}/search/{quote(f'{city} {tag}')}"
                print(f"[Город {c_idx}/{total_cities} | Тег {t_idx}/{len(pending)}] {region} -> {city} -> '{tag}'", flush=True)
                try:
                    await page.goto(search_url, wait_until="domcontentloaded", timeout=45000)
                    await _scroll_results(page, city, tag, max_pages=6)
                except Exception as e:
                    print(f"[2ГИС] Ошибка на {city} ({tag}): {e}", flush=True)
                mark_search_done("2gis", city.strip(), tag.strip())

                if batch_counter >= SESSION_BATCH_SIZE:
                    pause = int(random.uniform(*SESSION_BREAK_SEC))
                    batch_counter = 0
                    await _sleep_with_countdown(pause)
                else:
                    await asyncio.sleep(random.uniform(MIN_DELAY_SEC, MAX_DELAY_SEC))

        await browser.close()
    print(f"[2ГИС] Сбор завершён. Новых записей: {total_saved}", flush=True)


if __name__ == "__main__":
    asyncio.run(run_2gis_parser(headless=False))
