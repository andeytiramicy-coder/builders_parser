import re
import socket
import sqlite3
import subprocess
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin, urlparse
import requests
import urllib3
from bs4 import BeautifulSoup
from live_logger import log_event

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
TG_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/([a-zA-Z0-9_]{3,32})", re.I)
TG_AT_RE = re.compile(r"(?:telegram|телеграм|тг)[^a-zA-Z0-9_@]{0,12}@([a-zA-Z0-9_]{4,32})", re.I)
WA_RE = re.compile(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com/send\?phone=|whatsapp\.com)/?([0-9+]{7,20})", re.I)
PHONE_RE = re.compile(r"(?:\+7|8|7)[\s\-()‒–—]*\d{3}[\s\-()‒–—]*\d{3}[\s\-‒–—]*\d{2}[\s\-‒–—]*\d{2}")

BAD_EMAIL_PREFIXES = (
    "noreply", "no-reply", "donotreply", "mailer-daemon", "postmaster",
    "webmaster", "abuse", "admin@wix", "example@", "test@", "user@",
)
BAD_EMAIL_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".pdf")
BAD_TG = {"share", "joinchat", "s", "iv", "proxy", "socks", "addstickers"}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

@lru_cache(maxsize=2048)
def has_valid_mx(domain: str) -> bool:
    domain = domain.strip().lower().rstrip(".")
    if not domain or "." not in domain:
        return False
    try:
        import dns.resolver  # type: ignore
        answers = dns.resolver.resolve(domain, "MX", lifetime=2.0)
        if any(str(r.exchange).strip(".") for r in answers):
            return True
    except Exception:
        pass
    try:
        res = subprocess.run(["nslookup", "-type=mx", domain], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2)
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
    if any(e.endswith(ext) for ext in BAD_EMAIL_EXTS) or any(e.startswith(p) for p in BAD_EMAIL_PREFIXES):
        return False
    local, _, domain = e.partition("@")
    return bool(local and domain and "." in domain and has_valid_mx(domain))

def extract_all_contacts(html: str) -> dict[str, set[str]]:
    emails = {m.strip().lower().rstrip(".,;:") for m in EMAIL_RE.findall(html) if is_valid_email(m.strip().lower().rstrip(".,;:"))}
    raw_tgs = TG_RE.findall(html) + TG_AT_RE.findall(html)
    tgs = {f"https://t.me{h}" for h in raw_tgs if h.lower() not in BAD_TG}
    was = {f"https://wa.me{re.sub(r'[^0-9]', '', p)}" for p in WA_RE.findall(html) if len(re.sub(r"[^0-9]", "", p)) >= 10}
    phones = {"+" + ("7" + d[1:] if len(d) == 11 and d.startswith("8") else d) for p in PHONE_RE.findall(html) if len(d := re.sub(r"[^0-9]", "", p)) >= 10}
    return {"email": emails, "telegram": tgs, "whatsapp": was, "phones": phones}

def fetch_page(url: str, timeout: int = 8) -> str:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True, verify=False)
        if resp.status_code == 200:
            return resp.text
    except Exception:
        pass
    return ""

def find_contact_links(base_url: str, html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    keywords = ("contact", "kontakty", "o-kompanii", "about", "kontakt", "реквизит", "контакт")
    base_netloc = urlparse(base_url).netloc
    for a in soup.find_all("a", href=True):
        href, text = a["href"].strip(), (a.get_text() or "").lower()
        if any(k in href.lower() or k in text for k in keywords):
            full = urljoin(base_url, href)
            if urlparse(full).netloc == base_netloc:
                links.add(full)
    return list(links)[:4]

def enrich_website(url: str) -> dict[str, str]:
    if not url:
        return {"email": "", "telegram": "", "whatsapp": "", "phones": ""}
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    html = fetch_page(url)
    if not html and url.startswith("https://"):
        html = fetch_page("http://" + url[8:])
    if not html:
        return {"email": "", "telegram": "", "whatsapp": "", "phones": ""}
    agg = extract_all_contacts(html)
    if not agg["email"] or not agg["telegram"]:
        for sub_url in find_contact_links(url, html):
            sub_html = fetch_page(sub_url)
            if sub_html:
                sub_c = extract_all_contacts(sub_html)
                for k in agg:
                    agg[k].update(sub_c[k])
    return {
        "email": ", ".join(sorted(agg["email"])[:3]),
        "telegram": ", ".join(sorted(agg["telegram"])[:2]),
        "whatsapp": ", ".join(sorted(agg["whatsapp"])[:2]),
        "phones": ", ".join(sorted(agg["phones"])[:3]),
    }

def enrich_database(limit: int = 200) -> dict:
    if not DB_PATH.exists():
        log_event("САЙТЫ", "ОШИБКА", f"База данных не найдена: {DB_PATH}")
        return {"checked": 0, "updated": 0}
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    cur = conn.cursor()
    cur.execute(
        "SELECT rowid, name, website FROM companies "
        "WHERE website IS NOT NULL AND TRIM(website) != '' "
        "AND (COALESCE(email,'') = '' OR COALESCE(telegram,'') = '' OR COALESCE(whatsapp,'') = '') "
        "ORDER BY rowid DESC LIMIT ?",
        (limit,),
    )
    targets = cur.fetchall()
    total = len(targets)
    log_event("САЙТЫ", "ПРОГРЕСС", f"Очередь сайтов на обход кода страницы: {total} шт.")
    updated = 0
    for idx, (comp_id, name, website) in enumerate(targets, 1):
        log_event("САЙТЫ", "ПРОГРЕСС", f"[{idx}/{total}] Сканирую {website} ({name})...")
        res = enrich_website(website)
        found = [f"{k}={v}" for k, v in res.items() if v]
        if found:
            cur.execute(
                "UPDATE companies SET "
                "email=CASE WHEN COALESCE(email,'')='' THEN ? ELSE email END, "
                "telegram=CASE WHEN COALESCE(telegram,'')='' THEN ? ELSE telegram END, "
                "whatsapp=CASE WHEN COALESCE(whatsapp,'')='' THEN ? ELSE whatsapp END, "
                "phones=CASE WHEN COALESCE(phones,'')='' THEN ? ELSE phones END WHERE rowid=?",
                (res["email"], res["telegram"], res["whatsapp"], res["phones"], comp_id),
            )
            conn.commit()
            updated += 1
            log_event("САЙТЫ", "УСПЕХ", f"[{idx}/{total}] {name} -> {', '.join(found)}")
    conn.close()
    log_event("САЙТЫ", "УСПЕХ", f"Обход сайтов завершён: проверено {total}, обновлено {updated}")
    return {"checked": total, "updated": updated}

if __name__ == "__main__":
    enrich_database(limit=200)
