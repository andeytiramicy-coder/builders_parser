import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Callable

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"
RUN_LOG = BASE_DIR / "run.log"

LEVEL_ICONS = {
    "СТАРТ": "▶",
    "ПРОГРЕСС": "⏳",
    "УСПЕХ": "✅",
    "ПАУЗА": "⚠️",
    "ОШИБКА": "❌",
}

_STATUS_HOOK: Callable[[str], None] | None = None
_CURRENT_STAGE = "Ожидание запуска"

def set_status_hook(fn: Callable[[str], None] | None) -> None:
    global _STATUS_HOOK
    _STATUS_HOOK = fn

def get_db_counters() -> dict[str, int]:
    if not DB_PATH.exists():
        return {"total": 0, "emails": 0, "sent": 0}
    try:
        with sqlite3.connect(DB_PATH, timeout=5.0) as conn:
            total = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
            emails = conn.execute("SELECT COUNT(*) FROM companies WHERE COALESCE(email, '') != ''").fetchone()[0]
            cols = {r[1] for r in conn.execute("PRAGMA table_info(companies)").fetchall()}
            sent = conn.execute("SELECT COUNT(*) FROM companies WHERE email_sent = 1").fetchone()[0] if "email_sent" in cols else 0
            return {"total": int(total), "emails": int(emails), "sent": int(sent)}
    except Exception:
        return {"total": 0, "emails": 0, "sent": 0}

def log_event(tag: str, level: str, message: str, update_stage: bool = True) -> str:
    global _CURRENT_STAGE
    ts = datetime.now().strftime("%H:%M:%S")
    icon = LEVEL_ICONS.get(level.upper(), "•")
    clean_tag = tag.strip("[]").upper()
    line = f"[{ts}] {icon} [{clean_tag}] [{level.upper()}] {message}"
    print(line, flush=True)
    try:
        with RUN_LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    if update_stage:
        _CURRENT_STAGE = f"[{clean_tag}] {message}"
        if _STATUS_HOOK:
            try:
                _STATUS_HOOK(_CURRENT_STAGE)
            except Exception:
                pass
    return line

def format_status_banner() -> str:
    c = get_db_counters()
    return f"Статус: {_CURRENT_STAGE}  |  База: {c['total']} комп.  |  С Email: {c['emails']}  |  Отправлено: {c['sent']}"
