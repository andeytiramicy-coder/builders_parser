import csv
import sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd
from config import DB_PATH, EXPORT_DIR, SEARCH_TAGS, TARGETS_2GIS

def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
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
                email TEXT DEFAULT '',
                telegram TEXT DEFAULT '',
                whatsapp TEXT DEFAULT '',
                address TEXT,
                created_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS search_progress (
                source TEXT NOT NULL,
                city TEXT NOT NULL,
                tag TEXT NOT NULL,
                PRIMARY KEY (source, city, tag)
            )
            """
        )
        cols = {r[1] for r in conn.execute("PRAGMA table_info(companies)").fetchall()}
        for col in ("website", "email", "telegram", "whatsapp"):
            if col not in cols:
                conn.execute(f"ALTER TABLE companies ADD COLUMN {col} TEXT DEFAULT ''")
        _sync_existing_progress(conn)


def _sync_existing_progress(conn: sqlite3.Connection) -> None:
    for info in TARGETS_2GIS.values():
        for city in info.get("cities", []):
            has_prog = conn.execute(
                "SELECT 1 FROM search_progress WHERE source = '2gis' AND city = ? LIMIT 1",
                (city,),
            ).fetchone()
            if has_prog:
                continue
            cnt_row = conn.execute(
                "SELECT COUNT(*) FROM companies WHERE source = '2gis' AND city = ?",
                (city,),
            ).fetchone()
            if cnt_row and cnt_row[0] >= 80:
                for tag in SEARCH_TAGS:
                    conn.execute(
                        "INSERT OR IGNORE INTO search_progress (source, city, tag) VALUES ('2gis', ?, ?)",
                        (city, tag),
                    )

def is_search_done(source: str, city: str, tag: str, db_path: Path = DB_PATH) -> bool:
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT 1 FROM search_progress WHERE source = ? AND city = ? AND tag = ?",
            (source, city, tag),
        ).fetchone()
        return row is not None

def mark_search_done(source: str, city: str, tag: str, db_path: Path = DB_PATH) -> None:
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO search_progress (source, city, tag) VALUES (?, ?, ?)",
            (source, city, tag),
        )

def _join_list(val) -> str:
    if not val:
        return ""
    if isinstance(val, (list, tuple, set)):
        return ", ".join(str(x).strip() for x in val if str(x).strip())
    return str(val).strip()

def save_company(data: dict, db_path: Path = DB_PATH) -> bool:
    url = (data.get("url") or "").strip()
    if not url:
        return False
    init_db(db_path)
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO companies (
                url, source, region, city, name, category,
                phones, messengers, website, email, telegram, whatsapp, address, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                url,
                data.get("source", ""),
                data.get("region", ""),
                data.get("city", ""),
                data.get("name", ""),
                data.get("category", ""),
                _join_list(data.get("phones")),
                _join_list(data.get("messengers")),
                _join_list(data.get("website")),
                _join_list(data.get("email")),
                _join_list(data.get("telegram")),
                _join_list(data.get("whatsapp")),
                data.get("address", ""),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        return cur.rowcount > 0

def get_all_companies(db_path: Path = DB_PATH) -> list[dict]:
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM companies
            ORDER BY
                (COALESCE(email, '') != '') DESC,
                (COALESCE(telegram, '') != '') DESC,
                (COALESCE(website, '') != '') DESC,
                (COALESCE(phones, '') != '') DESC,
                created_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]

def export_to_csv(
    rows: list[dict] | None = None,
    filename: str = "builders.csv",
    db_path: Path = DB_PATH,
) -> Path:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    records = rows if rows is not None else get_all_companies(db_path)
    out_path = EXPORT_DIR / filename
    if not records:
        out_path.write_text("", encoding="utf-8-sig")
        return out_path
    headers = list(records[0].keys())
    with out_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=headers, delimiter=";")
        writer.writeheader()
        writer.writerows(records)
    return out_path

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
