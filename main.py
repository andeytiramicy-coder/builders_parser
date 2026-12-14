import asyncio
import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import scrolledtext

os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import sqlite3
from card_scraper import enrich_cards_playwright
from config import DB_PATH, EXPORT_DIR, STOP_CATEGORY_WORDS
from contacts_enricher import enrich_database
from email_sender import send_commercial_proposals, send_test_to_self
from live_logger import format_status_banner, log_event, set_status_hook
from mail_checker import scan_bounces_and_update_db
from parser_2gis import run_2gis_parser
from parser_yandex import run_yandex_parser
from pipeline_runner import run_full_rf_pipeline
from storage import export_to_csv, export_to_excel, get_all_companies

def clean_and_export() -> None:
    log_event("ЭКСПОРТ", "СТАРТ", "Очистка базы от дублей и выгрузка в CSV + Excel...")
    rows = get_all_companies()
    if not rows:
        log_event("ЭКСПОРТ", "ПАУЗА", "База пуста — сначала запустите сбор данных.")
        return
    seen_phones: set[str] = set()
    cleaned: list[dict] = []
    for row in rows:
        cat_low = (row.get("category") or "").lower()
        if any(w.lower() in cat_low for w in STOP_CATEGORY_WORDS):
            continue
        phones = [p.strip() for p in (row.get("phones") or "").split(",") if p.strip()]
        if phones:
            new_p = [p for p in phones if p not in seen_phones]
            if not new_p:
                continue
            seen_phones.update(new_p)
            row["phones"] = ", ".join(new_p)
        cleaned.append(row)
    csv_f = export_to_csv(cleaned, filename="builders.csv")
    xlsx_f = export_to_excel(cleaned)
    log_event("ЭКСПОРТ", "УСПЕХ", f"Выгружено {len(cleaned)} компаний -> {csv_f.name} и {xlsx_f.name}")

def run_action(choice: str) -> None:
    if choice == "1":
        log_event("2ГИС", "СТАРТ", "Запуск парсинга 2ГИС по городам...")
        asyncio.run(run_2gis_parser(headless=False))
        log_event("САЙТЫ", "ПРОГРЕСС", "Дообогащение email с сайтов...")
        enrich_database(limit=200)
        export_to_csv(filename="builders.csv")
    elif choice == "2":
        log_event("ЯНДЕКС", "СТАРТ", "Запуск парсинга Яндекс Карт...")
        asyncio.run(run_yandex_parser())
        enrich_database(limit=200)
        export_to_csv(filename="builders.csv")
    elif choice == "3":
        log_event("КАРТОЧКИ", "СТАРТ", "Шаг 1/2: Открытие ссылок карточек в браузере (до 5000 шт.)...")
        with sqlite3.connect(DB_PATH) as conn:
            cards = [(int(r[0]), str(r[1])) for r in conn.execute(
                "SELECT rowid, url FROM companies WHERE url LIKE 'http%' AND (COALESCE(website,'')='' OR COALESCE(email,'')='') ORDER BY rowid DESC LIMIT 5000"
            ).fetchall()]
        upd_cards = asyncio.run(enrich_cards_playwright(DB_PATH, "companies", "rowid", "website", cards, tabs=3))
        log_event("САЙТЫ", "СТАРТ", f"Шаг 2/2: Обход кода сайтов (обновлено карточек: {upd_cards}, лимит 5000)...")
        stats = enrich_database(limit=5000)
        clean_and_export()
        log_event("САЙТЫ", "УСПЕХ", f"Обогащение завершено! Карточек: {upd_cards} | Сайтов: {stats}")
    elif choice == "4":
        clean_and_export()
    elif choice == "5":
        asyncio.run(run_full_rf_pipeline(parse_2gis=True))
    elif choice == "6":
        log_event("MAIL.RU", "СТАРТ", "Запуск отправки КП через Mail.ru...")
        res = send_commercial_proposals(limit=50)
        log_event("MAIL.RU", "УСПЕХ", f"Итог рассылки: {res}")
    elif choice == "7":
        log_event("MAIL.RU", "СТАРТ", "Проверка SMTP/IMAP и сканирование отскоков...")
        scan_bounces_and_update_db()
    elif choice == "8":
        log_event("MAIL.RU", "СТАРТ", "Отправка тестового КП только себе на почту...")
        send_test_to_self()

class _GuiStream:
    def __init__(self, widget: scrolledtext.ScrolledText, orig) -> None:
        self.widget, self.orig = widget, orig

    def write(self, msg: str) -> None:
        if self.orig:
            try: self.orig.write(msg); self.orig.flush()
            except Exception: pass
        if msg:
            self.widget.after(0, self._append, msg)

    def _append(self, msg: str) -> None:
        tag = "err" if ("❌" in msg or "[ОШИБКА]" in msg) else "ok" if ("✅" in msg or "[УСПЕХ]" in msg) else "warn" if ("⚠️" in msg or "[ПАУЗА]" in msg) else "step" if ("▶" in msg or "⏳" in msg) else "norm"
        self.widget.insert(tk.END, msg, tag)
        self.widget.see(tk.END)

    def flush(self) -> None:
        if self.orig:
            try: self.orig.flush()
            except Exception: pass

def gui_menu() -> None:
    root = tk.Tk()
    root.title("BUILDERS PARSER — Живой контроль процессов")
    root.geometry("820x600")
    root.configure(bg="#0f172a")

    top = tk.Frame(root, bg="#0f172a")
    top.pack(fill=tk.X, padx=14, pady=(10, 4))
    tk.Label(top, text="BUILDERS PARSER (2ГИС + Яндекс + Mail.ru)", bg="#0f172a", fg="#38bdf8", font=("Segoe UI", 12, "bold")).pack(side=tk.LEFT)
    tk.Button(top, text="📂 Папка exports", bg="#334155", fg="#fff", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, cursor="hand2", command=lambda: (EXPORT_DIR.mkdir(exist_ok=True), os.startfile(str(EXPORT_DIR)))).pack(side=tk.RIGHT, padx=(6, 0))
    tk.Button(top, text="📋 Копировать лог", bg="#334155", fg="#fff", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, padx=10, cursor="hand2", command=lambda: (root.clipboard_clear(), root.clipboard_append(log_box.get("1.0", tk.END)))).pack(side=tk.RIGHT)

    status_var = tk.StringVar(value=format_status_banner())
    tk.Label(root, textvariable=status_var, bg="#1e293b", fg="#fde047", font=("Consolas", 9, "bold"), anchor="w", padx=10, pady=6).pack(fill=tk.X, padx=14, pady=(2, 8))
    set_status_hook(lambda _s: root.after(0, lambda: status_var.set(format_status_banner())))

    btn_frame = tk.Frame(root, bg="#0f172a")
    btn_frame.pack(fill=tk.X, padx=14)
    buttons: list[tk.Button] = []

    log_box = scrolledtext.ScrolledText(root, bg="#020617", fg="#e2e8f0", font=("Consolas", 9), relief=tk.FLAT)
    for t, col in (("ok", "#4ade80"), ("err", "#f87171"), ("warn", "#facc15"), ("step", "#38bdf8"), ("norm", "#e2e8f0")):
        log_box.tag_config(t, foreground=col)
    log_box.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)
    sys.stdout = _GuiStream(log_box, sys.stdout)
    sys.stderr = _GuiStream(log_box, sys.stderr)

    def _refresh_timer() -> None:
        status_var.set(format_status_banner())
        root.after(3000, _refresh_timer)
    _refresh_timer()

    def _launch(code: str, title: str) -> None:
        for b in buttons: b.configure(state=tk.DISABLED)
        def _worker() -> None:
            try: run_action(code)
            except Exception as exc: log_event("СИСТЕМА", "ОШИБКА", f"{title}: {exc}")
            finally: root.after(0, lambda: [b.configure(state=tk.NORMAL) for b in buttons])
        threading.Thread(target=_worker, daemon=True).start()

    actions = [
        ("1", "1 — Парсинг 2ГИС (РФ, Казахстан, Узбекистан, Киргизия)", "#2563eb"),
        ("2", "2 — Парсинг Яндекс Карт (Крым, ДНР, ЛНР, Запорожская обл.)", "#0284c7"),
        ("3", "3 — Дообогатить контакты с карточек и сайтов (Email, TG, WA)", "#0d9488"),
        ("4", "4 — Очистка базы от дублей и выгрузка в CSV + Excel", "#16a34a"),
        ("5", "5 — Полный конвейер РФ (2ГИС -> Карточки -> Сайты -> mail_ready)", "#7c3aed"),
        ("6", "6 — B2B Email-рассылка (Mail.ru, КП + учёт отправленных)", "#d97706"),
        ("7", "7 — Проверка почты Mail.ru и отскоков доставки (IMAP/SMTP)", "#db2777"),
        ("8", "8 — Тест письма ТОЛЬКО СЕБЕ на почту (проверка текста и PDF)", "#4f46e5"),
    ]
    for code, label, color in actions:
        btn = tk.Button(btn_frame, text=label, bg=color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, anchor="w", padx=12, pady=5, cursor="hand2", command=lambda c=code, t=label: _launch(c, t))
        btn.pack(fill=tk.X, pady=2)
        buttons.append(btn)

    root.protocol("WM_DELETE_WINDOW", lambda: (root.destroy(), os._exit(0)))
    root.mainloop()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in {"1", "2", "3", "4", "5", "6", "7"}:
        run_action(sys.argv[1])
    else:
        gui_menu()
