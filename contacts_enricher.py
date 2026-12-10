import re
import sqlite3
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,10}")
TG_RE = re.compile(r"(?:https?://)?(?:t\.me|telegram\.me)/([a-zA-Z0-9_]{3,32})", re.I)
TG_USER_RE = re.compile(r"(?:telegram|телеграм|тг)[^a-zA-Z0-9_@]{0,12}@([a-zA-Z0-9_]{4,32})", re.I)
WA_RE = re.compile(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com/send\?phone=|whatsapp\.com)/?([0-9+]{7,20})", re.I)
HREF_RE = re.compile(r'href=["\'](https?://[^"\'\s<>]+)["\']', re.I)
URL_RE = re.compile(r'https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,10}[^"\'\s<>\\]*', re.I)

BAD_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".woff", ".woff2", ".ttf", ".css", ".js", ".ico", ".json", ".xml")
BAD_TG = {"share", "joinchat", "s", "iv", "proxy", "socks", "addstickers", "2gis", "yandex"}
SKIP_DOMAINS = (
    "2gis.", "yandex.", "ya.ru", "google.", "gstatic.", "yastatic.", "vk.com",
    "instagram.com", "facebook.com", "youtube.com", "youtu.be", "apple.com",
    "play.google", "t.me", "telegram.me", "wa.me", "whatsapp.com", "viber.com",
    "ok.ru", "w3.org", "schema.org", "sentry.io", "doubleclick.net", "mail.ru",
)
CONTACT_SLUGS = ("", "/contacts", "/contact", "/kontakty", "/o-kompanii", "/about")

def _normalize_url(raw: str) -> str:
    url = (raw or "").strip()
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url.rstrip("/")

def _fetch_html(url: str, timeout: float = 5.0) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0 Safari/537.36",
            "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "")
            if "text" not in ctype and "html" not in ctype and "json" not in ctype and ctype != "":
                return ""
            return resp.read(500_000).decode("utf-8", errors="ignore")
    except Exception:
        return ""

def extract_contacts_from_html(html: str) -> dict[str, str]:
    emails: list[str] = []
    for m in EMAIL_RE.findall(html):
        low = m.lower()
        if any(low.endswith(ext) for ext in BAD_EXT) or "2gis" in low or "yandex" in low or "example" in low:
            continue
        if low not in emails:
            emails.append(low)

    tgs: list[str] = []
    for handle in TG_RE.findall(html) + TG_USER_RE.findall(html):
        if handle.lower() in BAD_TG:
            continue
        link = f"https://t.me{handle}"
        if link not in tgs:
            tgs.append(link)

    was: list[str] = []
    for phone in WA_RE.findall(html):
        digits = re.sub(r"\D", "", phone)
        if len(digits) >= 8:
            link = f"https://wa.me{digits}"
            if link not in was:
                was.append(link)

    return {
        "email": ", ".join(emails[:3]),
        "telegram": ", ".join(tgs[:2]),
        "whatsapp": ", ".join(was[:2]),
    }

def scrape_card_page(card_url: str, timeout: float = 5.0) -> dict[str, str]:
    html = _fetch_html(card_url, timeout=timeout)
    if not html:
        return {"website": "", "email": "", "telegram": "", "whatsapp": ""}

    contacts = extract_contacts_from_html(html)
    website = ""
    candidates = HREF_RE.findall(html) + URL_RE.findall(html)
    for raw_url in candidates:
        clean = raw_url.rstrip("/.,;)")
        low = clean.lower()
        if any(bad in low for bad in SKIP_DOMAINS):
            continue
        if any(low.endswith(ext) for ext in BAD_EXT):
            continue
        website = clean
        break

    contacts["website"] = website
    return contacts

def scrape_site_contacts(website: str, timeout: float = 5.0) -> dict[str, str]:
    base = _normalize_url(website)
    if not base:
        return {"email": "", "telegram": "", "whatsapp": ""}

    agg_email: list[str] = []
    agg_tg: list[str] = []
    agg_wa: list[str] = []

    for slug in CONTACT_SLUGS:
        target = urllib.parse.urljoin(base + "/", slug.lstrip("/")) if slug else base
        html = _fetch_html(target, timeout=timeout)
        if not html:
            continue
        found = extract_contacts_from_html(html)
        for item in found["email"].split(", "):
            if item and item not in agg_email:
                agg_email.append(item)
        for item in found["telegram"].split(", "):
            if item and item not in agg_tg:
                agg_tg.append(item)
        for item in found["whatsapp"].split(", "):
            if item and item not in agg_wa:
                agg_wa.append(item)
        if agg_email and (agg_tg or agg_wa):
            break

    return {
        "email": ", ".join(agg_email[:3]),
        "telegram": ", ".join(agg_tg[:2]),
        "whatsapp": ", ".join(agg_wa[:2]),
    }

def _ensure_columns(con: sqlite3.Connection, table: str) -> set[str]:
    cols = {row[1] for row in con.execute(f"PRAGMA table_info({table})").fetchall()}
    for col in ("website", "email", "telegram", "whatsapp"):
        if col not in cols:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT DEFAULT ''")
            cols.add(col)
    con.commit()
    return cols

def enrich_database(db_path: Path | str = "builders.db", max_workers: int = 8) -> int:
    con = sqlite3.connect(str(db_path))
    tbl_row = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchone()
    if not tbl_row:
        con.close()
        return 0

    table = tbl_row[0]
    cols = _ensure_columns(con, table)
    pk_col = "id" if "id" in cols else "rowid"
    site_col = "website" if "website" in cols else ("site" if "site" in cols else None)
    if not site_col:
        con.close()
        return 0

    updated = 0

    if "url" in cols:
        card_rows = con.execute(
            f"SELECT {pk_col}, url FROM {table} "
            f"WHERE url IS NOT NULL AND TRIM(url) != '' AND COALESCE({site_col}, '') = ''"
        ).fetchall()
        total_cards = len(card_rows)
        if total_cards:
            print(f"[Обогащение] Проверка карточек без сайта: {total_cards} шт...", flush=True)
            done = 0
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                f_cards = {pool.submit(scrape_card_page, u): rid for rid, u in card_rows}
                for fut in as_completed(f_cards):
                    done += 1
                    rid = f_cards[fut]
                    try:
                        res = fut.result()
                    except Exception:
                        res = {}
                    if res.get("website") or res.get("email") or res.get("telegram") or res.get("whatsapp"):
                        con.execute(
                            f"UPDATE {table} SET "
                            f"{site_col} = CASE WHEN COALESCE({site_col},'')='' THEN ? ELSE {site_col} END, "
                            f"email = CASE WHEN COALESCE(email,'')='' THEN ? ELSE email END, "
                            f"telegram = CASE WHEN COALESCE(telegram,'')='' THEN ? ELSE telegram END, "
                            f"whatsapp = CASE WHEN COALESCE(whatsapp,'')='' THEN ? ELSE whatsapp END "
                            f"WHERE {pk_col} = ?",
                            (res["website"], res["email"], res["telegram"], res["whatsapp"], rid),
                        )
                        updated += 1
                    if done % 25 == 0 or done == total_cards:
                        con.commit()
                        print(f"[Обогащение] Карточки: {done}/{total_cards} | Найдено сайтов/контактов: {updated}", flush=True)

    site_rows = con.execute(
        f"SELECT {pk_col}, {site_col} FROM {table} "
        f"WHERE {site_col} IS NOT NULL AND TRIM({site_col}) != '' "
        f"AND (COALESCE(email, '') = '' OR COALESCE(telegram, '') = '')"
    ).fetchall()
    total_sites = len(site_rows)
    if total_sites:
        print(f"[Обогащение] Обход сайтов компаний: {total_sites} шт...", flush=True)
        done = 0
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            f_sites = {pool.submit(scrape_site_contacts, site): rid for rid, site in site_rows}
            for fut in as_completed(f_sites):
                done += 1
                rid = f_sites[fut]
                try:
                    res = fut.result()
                except Exception:
                    res = {}
                if res.get("email") or res.get("telegram") or res.get("whatsapp"):
                    con.execute(
                        f"UPDATE {table} SET "
                        f"email = CASE WHEN COALESCE(email,'')='' THEN ? ELSE email END, "
                        f"telegram = CASE WHEN COALESCE(telegram,'')='' THEN ? ELSE telegram END, "
                        f"whatsapp = CASE WHEN COALESCE(whatsapp,'')='' THEN ? ELSE whatsapp END "
                        f"WHERE {pk_col} = ?",
                        (res["email"], res["telegram"], res["whatsapp"], rid),
                    )
                    updated += 1
                if done % 25 == 0 or done == total_sites:
                    con.commit()
                    print(f"[Обогащение] Сайты: {done}/{total_sites} | Найдено контактов: {updated}", flush=True)

    con.commit()
    con.close()
    return updated

if __name__ == "__main__":
    count = enrich_database(Path(__file__).parent / "builders.db")
    print(f"Обогащено записей: {count}", flush=True)
