import asyncio
import sqlite3
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from card_scraper import enrich_cards_playwright, extract_contacts

CONTACT_SLUGS = ("", "/contacts", "/contact", "/kontakty", "/o-kompanii", "/about")


def _fetch_html(url: str, timeout: float = 5.0) -> str:
    base = url.strip()
    if not base:
        return ""
    if not base.startswith(("http://", "https://")):
        base = "https://" + base
    req = urllib.request.Request(
        base,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if ctype and "text" not in ctype and "html" not in ctype:
                return ""
            return resp.read(350_000).decode("utf-8", errors="ignore")
    except Exception:
        return ""


def scrape_site_contacts(website: str) -> dict[str, str]:
    base = website.strip().rstrip("/")
    if not base:
        return {"email": "", "telegram": "", "whatsapp": ""}
    if not base.startswith(("http://", "https://")):
        base = "https://" + base
    emails, tgs, was = [], [], []
    for slug in CONTACT_SLUGS:
        target = urllib.parse.urljoin(base + "/", slug.lstrip("/")) if slug else base
        html = _fetch_html(target)
        if not html:
            continue
        res = extract_contacts(html)
        emails.extend(x for x in res["email"].split(", ") if x and x not in emails)
        tgs.extend(x for x in res["telegram"].split(", ") if x and x not in tgs)
        was.extend(x for x in res["whatsapp"].split(", ") if x and x not in was)
        if emails and (tgs or was):
            break
    return {"email": ", ".join(emails[:3]), "telegram": ", ".join(tgs[:2]), "whatsapp": ", ".join(was[:2])}


def enrich_database(db_path: Path | str = "builders.db", max_workers: int = 8) -> int:
    db_file = Path(db_path)
    con = sqlite3.connect(str(db_file))
    row = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone()
    if not row:
        con.close()
        return 0
    table = row[0]
    cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
    for col in ("website", "email", "telegram", "whatsapp"):
        if col not in cols:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT DEFAULT ''")
            cols.add(col)
    con.commit()
    pk_col = "id" if "id" in cols else "rowid"
    site_col = "website" if "website" in cols else ("site" if "site" in cols else None)
    if not site_col:
        con.close()
        return 0

    card_rows = (
        con.execute(
            f"SELECT {pk_col}, url FROM {table} WHERE url IS NOT NULL AND TRIM(url)!='' AND COALESCE({site_col},'')=''"
        ).fetchall()
        if "url" in cols
        else []
    )
    con.close()

    updated = asyncio.run(enrich_cards_playwright(db_file, table, pk_col, site_col, card_rows, tabs=3))

    con = sqlite3.connect(str(db_file))
    site_rows = con.execute(
        f"SELECT {pk_col}, {site_col} FROM {table} WHERE COALESCE({site_col},'')!='' AND (COALESCE(email,'')='' OR COALESCE(telegram,'')='')"
    ).fetchall()
    total = len(site_rows)
    if total:
        print(f"[Обогащение] Обход сайтов: {total} шт...", flush=True)
        done = 0
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            fmap = {pool.submit(scrape_site_contacts, s): rid for rid, s in site_rows}
            for fut in as_completed(fmap):
                done += 1
                res = fut.result()
                if any(res.values()):
                    con.execute(
                        f"UPDATE {table} SET email=CASE WHEN COALESCE(email,'')='' THEN ? ELSE email END, "
                        f"telegram=CASE WHEN COALESCE(telegram,'')='' THEN ? ELSE telegram END, "
                        f"whatsapp=CASE WHEN COALESCE(whatsapp,'')='' THEN ? ELSE whatsapp END WHERE {pk_col}=?",
                        (res["email"], res["telegram"], res["whatsapp"], fmap[fut]),
                    )
                    updated += 1
                if done % 10 == 0 or done == total:
                    con.commit()
                    print(f"[Обогащение] Сайты: {done}/{total} | Найдено: {updated}", flush=True)
    con.commit()
    con.close()
    return updated


if __name__ == "__main__":
    print(f"Обогащено записей: {enrich_database(Path(__file__).parent / 'builders.db')}", flush=True)
