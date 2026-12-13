import asyncio
import sqlite3
from pathlib import Path
from card_scraper import enrich_cards_playwright
from config import DB_PATH, STOP_CATEGORY_WORDS
from contacts_enricher import enrich_database
from live_logger import log_event
from parser_2gis import run_2gis_parser
from storage import export_to_csv, export_to_excel, get_all_companies, init_db

def _get_cards_without_contacts(limit: int = 2000) -> list[tuple[int, str]]:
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

async def run_full_rf_pipeline(parse_2gis: bool = True, card_limit: int = 2000, site_limit: int = 5000) -> dict:
    log_event("КОНВЕЙЕР", "СТАРТ", "Запуск полного цикла сбора по РФ для Mail.ru")
    try:
        if parse_2gis:
            log_event("2ГИС", "ПРОГРЕСС", "Этап 1/4: Сбор строительных компаний по городам РФ...")
            await run_2gis_parser(headless=False)
            log_event("2ГИС", "УСПЕХ", "Этап 1/4 завершён: данные 2ГИС сохранены в БД")

        cards = _get_cards_without_contacts(limit=card_limit)
        log_event("КАРТОЧКИ", "ПРОГРЕСС", f"Этап 2/4: Дообогащение {len(cards)} карточек через Playwright...")
        cards_upd = await enrich_cards_playwright(DB_PATH, "companies", "rowid", "website", cards, tabs=3)
        log_event("КАРТОЧКИ", "УСПЕХ", f"Этап 2/4 завершён: обновлено карточек {cards_upd}")

        log_event("САЙТЫ", "ПРОГРЕСС", f"Этап 3/4: Обход сайтов и MX-валидация email (лимит {site_limit})...")
        site_stats = enrich_database(limit=site_limit)
        log_event("САЙТЫ", "УСПЕХ", f"Этап 3/4 завершён: {site_stats}")

        log_event("ЭКСПОРТ", "ПРОГРЕСС", "Этап 4/4: Формирование чистых файлов mail_ready.csv и mail_ready.xlsx...")
        csv_p, xlsx_p, count = export_mail_ready()
        log_event("ЭКСПОРТ", "УСПЕХ", f"Готово к рассылке Mail.ru: {count} уникальных адресов -> {xlsx_p.name}")
        return {"cards_updated": cards_upd, "sites": site_stats, "mail_ready_count": count}
    except Exception as exc:
        log_event("КОНВЕЙЕР", "ОШИБКА", f"Сбой выполнения: {exc}")
        raise

if __name__ == "__main__":
    asyncio.run(run_full_rf_pipeline(parse_2gis=True))
