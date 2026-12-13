import asyncio
import sqlite3
from pathlib import Path
from card_scraper import enrich_cards_playwright
from config import DB_PATH, STOP_CATEGORY_WORDS
from contacts_enricher import enrich_database
from parser_2gis import run_2gis_parser
from storage import export_to_csv, export_to_excel, get_all_companies, init_db

def _get_cards_without_contacts(limit: int = 80) -> list[tuple[int, str]]:
    init_db(DB_PATH)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT rowid, url FROM companies
            WHERE source = '2gis' AND url LIKE 'http%'
              AND (COALESCE(email, '') = '' OR COALESCE(phones, '') = '')
            ORDER BY rowid DESC LIMIT ?
            """,
            (limit,),
        )
        return [(int(r[0]), str(r[1])) for r in cur.fetchall()]

def export_mail_ready() -> tuple[Path, Path, int]:
    rows = get_all_companies(DB_PATH)
    seen_emails: set[str] = set()
    ready_rows: list[dict] = []
    for row in rows:
        cat_low = (row.get("category") or "").lower()
        if any(w.lower() in cat_low for w in STOP_CATEGORY_WORDS):
            continue
        raw_em = (row.get("email") or "").strip()
        if not raw_em or "@" not in raw_em:
            continue
        first_em = raw_em.split(",")[0].split(";")[0].strip().lower()
        if first_em in seen_emails:
            continue
        seen_emails.add(first_em)
        row["email"] = first_em
        ready_rows.append(row)

    csv_path = export_to_csv(ready_rows, filename="mail_ready.csv", db_path=DB_PATH)
    xlsx_path = export_to_excel(ready_rows, filename="mail_ready.xlsx", db_path=DB_PATH)
    return csv_path, xlsx_path, len(ready_rows)

async def run_full_rf_pipeline(parse_2gis: bool = True, card_limit: int = 80, site_limit: int = 200) -> dict:
    if parse_2gis:
        print("[1/4] Запуск сбора компаний из 2ГИС по городам РФ...", flush=True)
        await run_2gis_parser(headless=False)

    cards = _get_cards_without_contacts(limit=card_limit)
    print(f"[2/4] Дообогащение карточек 2ГИС через Playwright: {len(cards)} шт...", flush=True)
    cards_upd = await enrich_cards_playwright(DB_PATH, "companies", "rowid", "website", cards, tabs=3)

    print(f"[3/4] Обход сайтов и MX-валидация email (лимит {site_limit})...", flush=True)
    site_stats = enrich_database(limit=site_limit)

    print("[4/4] Формирование чистой базы для Mail.ru (mail_ready.csv / .xlsx)...", flush=True)
    csv_p, xlsx_p, count = export_mail_ready()
    print(f"✅ Готово для рассылки Mail.ru: {count} уникальных компаний -> {csv_p} | {xlsx_p}", flush=True)
    return {"cards_updated": cards_upd, "sites": site_stats, "mail_ready_count": count}

if __name__ == "__main__":
    asyncio.run(run_full_rf_pipeline(parse_2gis=True))
