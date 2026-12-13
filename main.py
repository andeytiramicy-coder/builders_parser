import asyncio
import os
import sys
import threading
import tkinter as tk
from tkinter import scrolledtext

os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
from config import STOP_CATEGORY_WORDS
from contacts_enricher import enrich_database
from email_sender import send_commercial_proposals
from mail_checker import scan_bounces_and_update_db
from parser_2gis import run_2gis_parser
from parser_yandex import run_yandex_parser
from pipeline_runner import run_full_rf_pipeline
from storage import export_to_csv, export_to_excel, get_all_companies

def _split_phones(raw: str) -> list[str]:
    return [p.strip() for p in (raw or "").split(",") if p.strip()]

def clean_and_export() -> None:
    rows = get_all_companies()
    if not rows:
        print("База пуста. Сначала запустите сбор данных (пункт 1 или 2).", flush=True)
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
    print(f"Всего в БД: {len(rows)} | Отсеяно по рубрикам: {skipped_stop} | Дублей по тел.: {skipped_dup}", flush=True)
    print(f"Готово к рассылке: {len(cleaned)} компаний -> {csv_file} и {xlsx_file}", flush=True)

def run_2gis_pipeline() -> None:
    asyncio.run(run_2gis_parser(headless=False))
    stats = enrich_database(limit=200)
    print(f"[Авто-конвейер 2ГИС] Дополнено контактов: {stats}", flush=True)
    clean_and_export()

def run_action(choice: str) -> None:
    if choice == "1":
        asyncio.run(run_2gis_parser(headless=False))
        print(f"[Обогащение] Дополнено контактов: {enrich_database(limit=200)}", flush=True)
        export_to_csv(filename="builders.csv")
    elif choice == "2":
        asyncio.run(run_yandex_parser())
        print(f"[Обогащение] Дополнено контактов: {enrich_database(limit=200)}", flush=True)
        export_to_csv(filename="builders.csv")
    elif choice == "3":
        print(f"[Обогащение] Дополнено записей: {enrich_database(limit=200)}", flush=True)
        print(f"Актуальный CSV сохранён: {export_to_csv(filename='builders.csv')}", flush=True)
    elif choice == "4":
        clean_and_export()
    elif choice == "5":
        print(f"[Полный конвейер РФ] Итог: {asyncio.run(run_full_rf_pipeline(parse_2gis=True))}", flush=True)
    elif choice == "6":
        print(f"[Рассылка] Итог: {send_commercial_proposals(limit=50)}", flush=True)
    elif choice == "7":
        print(f"[Проверка Mail.ru] Итог: {scan_bounces_and_update_db()}", flush=True)

class _GuiStream:
    def __init__(self, widget: scrolledtext.ScrolledText, orig) -> None:
        self.widget = widget
        self.orig = orig

    def write(self, msg: str) -> None:
        if self.orig:
            try:
                self.orig.write(msg)
                self.orig.flush()
            except Exception:
                pass
        if msg:
            self.widget.after(0, self._append, msg)

    def _append(self, msg: str) -> None:
        self.widget.insert(tk.END, msg)
        self.widget.see(tk.END)

    def flush(self) -> None:
        if self.orig:
            try:
                self.orig.flush()
            except Exception:
                pass

def gui_menu() -> None:
    root = tk.Tk()
    root.title("BUILDERS PARSER — Панель управления")
    root.geometry("760x540")
    root.configure(bg="#0f172a")

    tk.Label(root, text="BUILDERS PARSER (2ГИС + Яндекс + Рассылка)", bg="#0f172a", fg="#38bdf8", font=("Segoe UI", 13, "bold")).pack(pady=(12, 8))
    btn_frame = tk.Frame(root, bg="#0f172a")
    btn_frame.pack(fill=tk.X, padx=14)
    buttons: list[tk.Button] = []

    log_box = scrolledtext.ScrolledText(root, bg="#020617", fg="#e2e8f0", font=("Consolas", 9), relief=tk.FLAT)
    log_box.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

    sys.stdout = _GuiStream(log_box, sys.stdout)
    sys.stderr = _GuiStream(log_box, sys.stderr)

    def _launch(code: str, title: str) -> None:
        for b in buttons:
            b.configure(state=tk.DISABLED)
        print(f"\n▶ Запуск: {title}...", flush=True)
        def _worker() -> None:
            try:
                run_action(code)
                print(f"✅ Завершено: {title}", flush=True)
            except Exception as exc:
                print(f"❌ Ошибка ({title}): {exc}", flush=True)
            finally:
                root.after(0, lambda: [b.configure(state=tk.NORMAL) for b in buttons])
        threading.Thread(target=_worker, daemon=True).start()

    actions = [
        ("1", "1 — Парсинг 2ГИС (РФ, Казахстан, Узбекистан, Киргизия)", "#2563eb"),
        ("2", "2 — Парсинг Яндекс Карт (Крым, ДНР, ЛНР, Запорожская обл.)", "#0284c7"),
        ("3", "3 — Дообогатить контакты с карточек и сайтов (Email, TG, WA)", "#0d9488"),
        ("4", "4 — Очистка базы от дублей и выгрузка в CSV + Excel", "#16a34a"),
        ("5", "5 — Полный конвейер РФ (2ГИС -> Карточки -> Сайты -> mail_ready)", "#7c3aed"),
        ("6", "6 — B2B Email-рассылка (Mail.ru, КП + учёт отправленных)", "#d97706"),
        ("7", "7 — Проверка почты Mail.ru и отскоков доставки (IMAP/SMTP)", "#db2777"),
    ]
    for code, label, color in actions:
        btn = tk.Button(btn_frame, text=label, bg=color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, anchor="w", padx=12, pady=6, cursor="hand2", command=lambda c=code, t=label: _launch(c, t))
        btn.pack(fill=tk.X, pady=3)
        buttons.append(btn)

    def _on_close() -> None:
        try:
            root.destroy()
        finally:
            os._exit(0)

    root.protocol("WM_DELETE_WINDOW", _on_close)
    root.mainloop()

def menu() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in {"1", "2", "3", "4", "5", "6", "7"}:
        run_action(sys.argv[1])
        return
    if not sys.stdin or not sys.stdin.isatty():
        gui_menu()
        return
    while True:
        print("\n=== BUILDERS PARSER ===")
        print("1 — Парсинг 2ГИС (Россия, Казахстан, Узбекистан, Киргизия — с сохранением прогресса)")
        print("2 — Парсинг Яндекс Карт (ручной режим: Крым, ДНР, ЛНР, Запорожская обл.)")
        print("3 — Дообогатить контакты с карточек и сайтов (Email, Telegram, WhatsApp)")
        print("4 — Очистка базы от дублей и выгрузка в CSV + Excel (горячие лиды сверху)")
        print("5 — Авто-конвейер 2ГИС (продолжение сбора -> Обогащение -> CSV + Excel)")
        print("6 — B2B Email-рассылка (Mail.ru, персонализация + учёт отправленных)")
        print("7 — Проверка почты Mail.ru и отскоков доставки (IMAP/SMTP)")
        print("0 — Выход")
        choice = input("Выберите действие: ").strip()
        if choice == "0":
            break
        if choice in {"1", "2", "3", "4", "5", "6", "7"}:
            run_action(choice)
        else:
            print("Неверный выбор, повторите.")

if __name__ == "__main__":
    menu()
