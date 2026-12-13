import asyncio
from config import STOP_CATEGORY_WORDS
from contacts_enricher import enrich_database
from email_sender import send_commercial_proposals
from parser_2gis import run_2gis_parser
from parser_yandex import run_yandex_parser
from storage import export_to_csv, export_to_excel, get_all_companies


def _split_phones(raw: str) -> list[str]:
    return [p.strip() for p in (raw or "").split(",") if p.strip()]


def clean_and_export() -> None:
    rows = get_all_companies()
    if not rows:
        print("База пуста. Сначала запустите сбор данных (пункт 1 или 2).")
        return

    seen_phones: set[str] = set()
    cleaned: list[dict] = []
    skipped_stop = 0
    skipped_dup = 0

    for row in rows:
        cat_low = (row.get("category") or "").lower()
        if any(w.lower() in cat_low for w in STOP_CATEGORY_WORDS):
            skipped_stop += 1
            continue

        phones = _split_phones(row.get("phones", ""))
        if phones:
            new_phones = [p for p in phones if p not in seen_phones]
            if not new_phones:
                skipped_dup += 1
                continue
            seen_phones.update(new_phones)
            row["phones"] = ", ".join(new_phones)

        cleaned.append(row)

    csv_file = export_to_csv(cleaned, filename="builders.csv")
    xlsx_file = export_to_excel(cleaned)
    print(f"Всего в БД: {len(rows)} | Отсеяно по рубрикам: {skipped_stop} | Дублей по тел.: {skipped_dup}")
    print(f"Готово к рассылке: {len(cleaned)} компаний -> {csv_file} и {xlsx_file}")


def run_2gis_pipeline() -> None:
    asyncio.run(run_2gis_parser(headless=False))
    stats = enrich_database(limit=200)
    print(f"[Авто-конвейер 2ГИС] Дополнено контактов: {stats}")
    clean_and_export()


def menu() -> None:
    while True:
        print("\n=== BUILDERS PARSER ===")
        print("1 — Парсинг 2ГИС (Россия, Казахстан, Узбекистан, Киргизия — с сохранением прогресса)")
        print("2 — Парсинг Яндекс Карт (ручной режим: Крым, ДНР, ЛНР, Запорожская обл.)")
        print("3 — Дообогатить контакты с карточек и сайтов (Email, Telegram, WhatsApp)")
        print("4 — Очистка базы от дублей и выгрузка в CSV + Excel (горячие лиды сверху)")
        print("5 — Авто-конвейер 2ГИС (продолжение сбора -> Обогащение -> CSV + Excel)")
        print("6 — B2B Email-рассылка (Mail.ru, персонализация + учёт отправленных)")
        print("0 — Выход")
        choice = input("Выберите действие: ").strip()

        if choice == "1":
            asyncio.run(run_2gis_parser(headless=False))
            stats = enrich_database(limit=200)
            print(f"[Обогащение] Дополнено контактов: {stats}")
            export_to_csv(filename="builders.csv")
        elif choice == "2":
            asyncio.run(run_yandex_parser())
            stats = enrich_database(limit=200)
            print(f"[Обогащение] Дополнено контактов: {stats}")
            export_to_csv(filename="builders.csv")
        elif choice == "3":
            stats = enrich_database(limit=200)
            print(f"[Обогащение] Дополнено записей: {stats}")
            csv_file = export_to_csv(filename="builders.csv")
            print(f"Актуальный CSV сохранён: {csv_file}")
        elif choice == "4":
            clean_and_export()
        elif choice == "5":
            run_2gis_pipeline()
        elif choice == "6":
            res = send_commercial_proposals(limit=50)
            print(f"[Рассылка] Итог: {res}")
        elif choice == "0":
            break
        else:
            print("Неверный выбор, повторите.")


if __name__ == "__main__":
    menu()
