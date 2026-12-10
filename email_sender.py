import mimetypes, os, random, smtplib, sqlite3, time
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from config import BASE_DIR, DB_PATH

ENV_FILE = BASE_DIR / ".env"
TPL_FILE = BASE_DIR / "mail_template.txt"
ATTACH_DIR = BASE_DIR / "attachments"

def _load_env() -> dict[str, str]:
    vals = dict(os.environ)
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text("utf-8").splitlines():
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals

def _load_template() -> tuple[str, str]:
    lines = TPL_FILE.read_text("utf-8").splitlines()
    subj = lines[0].replace("SUBJECT:", "", 1).strip() if lines and lines[0].startswith("SUBJECT:") else "Коммерческое предложение"
    body = "\n".join(lines[1:] if lines and lines[0].startswith("SUBJECT:") else lines).strip()
    return subj, body

def _collect_attachments() -> list[Path]:
    ATTACH_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in ATTACH_DIR.iterdir() if p.is_file() and not p.name.startswith("~$"))
    total_mb = sum(p.stat().st_size for p in files) / (1024 * 1024)
    print(f"[Вложения] Файлов: {len(files)} ({total_mb:.2f} МБ) -> {', '.join(p.name for p in files) or 'нет'}", flush=True)
    return files

def _db_fetch_targets(limit: int) -> list[dict]:
    with sqlite3.connect(str(DB_PATH), timeout=30.0) as con:
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE IF NOT EXISTS sent_emails (email TEXT PRIMARY KEY, company_name TEXT, sent_at TEXT)")
        rows = con.execute(
            "SELECT name, city, email FROM companies WHERE COALESCE(email,'')!='' "
            "AND LOWER(TRIM(email)) NOT IN (SELECT LOWER(email) FROM sent_emails) LIMIT ?",
            (limit * 2,),
        ).fetchall()
        return [dict(r) for r in rows]

def _db_mark_sent(email: str, company_name: str) -> None:
    with sqlite3.connect(str(DB_PATH), timeout=30.0) as con:
        con.execute("CREATE TABLE IF NOT EXISTS sent_emails (email TEXT PRIMARY KEY, company_name TEXT, sent_at TEXT)")
        con.execute("INSERT OR IGNORE INTO sent_emails VALUES (?, ?, ?)", (email.lower(), company_name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

def _send_one(smtp: smtplib.SMTP_SSL, sender: str, to_addr: str, subject: str, body: str, files: list[Path]) -> None:
    print(f"[SMTP] Отправка на {to_addr}...", flush=True)
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, to_addr, subject
    msg.set_content(body)
    for fpath in files:
        ctype, _ = mimetypes.guess_type(fpath.name)
        maintype, subtype = (ctype.split("/", 1) if ctype else ("application", "octet-stream"))
        msg.add_attachment(fpath.read_bytes(), maintype=maintype, subtype=subtype, filename=fpath.name)
    smtp.send_message(msg)
    print(f"[SMTP] Доставлено -> {to_addr}", flush=True)

def run_email_campaign() -> None:
    env = _load_env()
    sender, password = env.get("SMTP_EMAIL", "").strip(), env.get("SMTP_PASSWORD", "").strip()
    if not sender or not password:
        print(f"[Рассылка] Заполните SMTP_EMAIL и SMTP_PASSWORD в {ENV_FILE}", flush=True)
        return

    files = _collect_attachments()
    mode = input("Режим (1 — тест себе, 2 — рассылка по базе): ").strip()
    subj_tpl, body_tpl = _load_template()

    if mode == "1":
        to_test = input(f"Кому отправить тест [{sender}]: ").strip() or sender
        print("[SMTP] Подключение к smtp.mail.ru:465...", flush=True)
        with smtplib.SMTP_SSL("smtp.mail.ru", 465, timeout=30) as smtp:
            smtp.login(sender, password)
            _send_one(smtp, sender, to_test, subj_tpl.format(name="СтройТест", city="Алматы"), body_tpl.format(name="СтройТест", city="Алматы"), files)
        return

    limit = int(input("Лимит писем за сессию: ").strip() or "25")
    rows = _db_fetch_targets(limit)
    sent = 0
    for r in rows:
        if sent >= limit:
            break
        to_addr = r["email"].split(",")[0].strip()
        if "@" not in to_addr:
            continue
        cname, city = r["name"] or "Коллеги", r["city"] or ""
        try:
            with smtplib.SMTP_SSL("smtp.mail.ru", 465, timeout=30) as smtp:
                smtp.login(sender, password)
                _send_one(smtp, sender, to_addr, subj_tpl.format(name=cname, city=city), body_tpl.format(name=cname, city=city), files)
            _db_mark_sent(to_addr, cname)
            sent += 1
            print(f"[Рассылка {sent}/{limit}] Готово ({cname})", flush=True)
            if sent < limit:
                wait_s = random.uniform(45, 90)
                print(f"[Пауза] Ожидание {wait_s:.0f} сек...", flush=True)
                time.sleep(wait_s)
        except Exception as e:
            print(f"[Рассылка] Ошибка отправки {to_addr}: {e}", flush=True)
    print(f"[Рассылка] Сессия завершена. Отправлено писем: {sent}", flush=True)
