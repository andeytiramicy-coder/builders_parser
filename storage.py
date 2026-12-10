from datetime import datetime
from pathlib import Path
import sqlite3
import pandas as pd
from config import DB_PATH, EXPORT_DIR


def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS companies (
                url TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                region TEXT,
                city TEXT,
                name TEXT,
                category TEXT,
                phones TEXT,
                messengers TEXT,
                website TEXT,
                address TEXT,
                created_at TEXT
            )
            """
        )


def save_company(data: dict, db_path: Path = DB_PATH) -> bool:
    url = (data.get("url") or "").strip()
    if not url:
        return False
    init_db(db_path)
    phones = data.get("phones") or ""
    if isinstance(phones, (list, tuple, set)):
        phones = ", ".join(str(p).strip() for p in phones if str(p).strip())
    messengers = data.get("messengers") or ""
    if isinstance(messengers, (list, tuple, set)):
        messengers = ", ".join(str(m).strip() for m in messengers if str(m).strip())

    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO companies (
                url, source, region, city, name, category,
                phones, messengers, website, address, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                url,
                data.get("source", ""),
                data.get("region", ""),
                data.get("city", ""),
                data.get("name", ""),
                data.get("category", ""),
                phones,
                messengers,
                data.get("website", ""),
                data.get("address", ""),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        return cur.rowcount > 0


def get_all_companies(db_path: Path = DB_PATH) -> list[dict]:
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM companies ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def export_to_excel(
    rows: list[dict] | None = None,
    filename: str | None = None,
    db_path: Path = DB_PATH,
) -> Path:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    records = rows if rows is not None else get_all_companies(db_path)
    if not filename:
        filename = f"builders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    out_path = EXPORT_DIR / filename
    df = pd.DataFrame(records)
    df.to_excel(out_path, index=False)
    return out_path
