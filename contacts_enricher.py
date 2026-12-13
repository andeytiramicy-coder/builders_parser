import logging
import re
import socket
import sqlite3
import subprocess
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+7|8|7|\+998|\+996)[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-()]*\d{2}[\s\-()]*\d{2}")

BAD_EMAIL_PREFIXES = (
    "noreply", "no-reply", "donotreply", "mailer-daemon", "postmaster",
    "webmaster", "abuse", "admin@wix", "example@", "test@", "user@",
)
BAD_EMAIL_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".pdf")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}


@lru_cache(maxsize=2048)
def has_valid_mx(domain: str) -> bool:
    domain = domain.strip().lower().rstrip(".")
    if not domain or "." not in domain:
        return False

    try:
        import dns.resolver  # type: ignore

        answers = dns.resolver.resolve(domain, "MX", lifetime=5.0)
        if any(str(r.exchange).strip(".") for r in answers):
            return True
    except Exception:
        pass

    try:
        res = subprocess.run(
            ["nslookup", "-type=mx", domain],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
        )
        out = (res.stdout or "").lower()
        if "mail exchanger" in out or "mx preference" in out:
            return True
    except Exception:
        pass

    try:
        socket.getaddrinfo(domain, 25)
        return True
    except Exception:
        return False


def is_valid_email(email: str) -> bool:
    e = email.strip().lower()
    if len(e) < 6 or len(e) > 120 or "@" not in e:
        return False
    if any(e.endswith(ext) for ext in BAD_EMAIL_EXTS):
        return False
    if any(e.startswith(pref) for pref in BAD_EMAIL_PREFIXES):
        return False
    local, _, domain = e.partition("@")
    if not local or not domain or "." not in domain:
        return False
    return has_valid_mx(domain)


def extract_emails_from_html(html: str) -> list[str]:
    found = set()
    for m in EMAIL_RE.findall(html):
        cand = m.strip().lower().rstrip(".,;:")
        if is_valid_email(cand):
            found.add(cand)
    return sorted(found)


def fetch_page(url: str, timeout: int = 10) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        if resp.status_code == 200 and "text/html" in resp.headers.get("Content-Type", ""):
            return resp.text
    except Exception as e:
        logger.debug("Ошибка загрузки %s: %s", url, e)
    return ""


def find_contact_links(base_url: str, html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    keywords = ("contact", "kontakty", "o-kompanii", "about", "kontakt", "реквизит", "контакт")
    base_netloc = urlparse(base_url).netloc

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = (a.get_text() or "").lower()
        if any(k in href.lower() or k in text for k in keywords):
            full = urljoin(base_url, href)
            if urlparse(full).netloc == base_netloc:
                links.add(full)
    return list(links)[:4]


def enrich_website(url: str) -> list[str]:
    if not url:
        return []
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    html = fetch_page(url)
    if not html:
        return []

    emails = set(extract_emails_from_html(html))
    if not emails:
        for sub_url in find_contact_links(url, html):
            sub_html = fetch_page(sub_url)
            if sub_html:
                emails.update(extract_emails_from_html(sub_html))
    return sorted(emails)


def enrich_database(limit: int = 200) -> dict:
    if not DB_PATH.exists():
        logger.error("База данных не найдена: %s", DB_PATH)
        return {"checked": 0, "updated": 0, "invalid_removed": 0}

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT rowid, name, website, email FROM companies")
    all_rows = cur.fetchall()

    invalid_removed = 0
    for comp_id, name, website, raw_email in all_rows:
        if not raw_email or not raw_email.strip():
            continue
        parts = [p.strip() for p in re.split(r"[,;|\s]+", raw_email) if p.strip()]
        valid_parts = [p.lower() for p in parts if is_valid_email(p)]
        cleaned = ", ".join(dict.fromkeys(valid_parts))
        if cleaned != raw_email.strip():
            cur.execute("UPDATE companies SET email = ? WHERE rowid = ?", (cleaned, comp_id))
            invalid_removed += 1
            logger.info("Очищен невалидный email у [%s]: '%s' -> '%s'", name, raw_email, cleaned)
    conn.commit()

    cur.execute(
        """
        SELECT rowid, name, website
        FROM companies
        WHERE website IS NOT NULL AND TRIM(website) != ''
          AND (email IS NULL OR TRIM(email) = '')
        ORDER BY rowid ASC
        LIMIT ?
        """,
        (limit,),
    )
    targets = cur.fetchall()

    updated = 0
    for comp_id, name, website in targets:
        emails = enrich_website(website)
        if emails:
            joined = ", ".join(emails)
            cur.execute("UPDATE companies SET email = ? WHERE rowid = ?", (joined, comp_id))
            conn.commit()
            updated += 1
            logger.info("Найдены валидные email для %s (%s): %s", name, website, joined)

    conn.close()
    return {"checked": len(targets), "updated": updated, "invalid_removed": invalid_removed}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    stats = enrich_database(limit=200)
    print("Результат обогащения и MX-валидации:", stats)
