import asyncio
from config import STOP_CATEGORY_WORDS
from parser_2gis import run_2gis_parser
from parser_yandex import run_yandex_parser
from storage import export_to_excel, get_all_companies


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

    out_file = export_to_excel(cleaned)
    print(f"Всего в БД: {len(rows)} | Отсеяно по рубрикам: {skipped_stop} | Дублей по тел.: {skipped_dup}")
    print(f"Готово к рассылке: {len(cleaned)} компаний -> {out_file}")


def menu() -> None:
    while True:
        print("\n=== BUILDERS PARSER ===")
        print("1 — Парсинг 2ГИС (Казахстан, Узбекистан, Киргизия)")
        print("2 — Парсинг Яндекс Карт (Крым, ДНР, ЛНР, Запорожская обл.)")
        print("3 — Очистка базы от дублей и выгрузка в Excel")
        print("0 — Выход")
        choice = input("Выберите действие: ").strip()

        if choice == "1":
            asyncio.run(run_2gis_parser(headless=False))
        elif choice == "2":
            asyncio.run(run_yandex_parser())
        elif choice == "3":
            clean_and_export()
        elif choice == "0":
            break
        else:
            print("Неверный выбор, повторите.")


if __name__ == "__main__":
    menu()
