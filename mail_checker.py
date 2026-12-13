import email
import imaplib
import os
import re
import smtplib
import sqlite3
from pathlib import Path
from dotenv import load_dotenv
from email_report import export_sent_report

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.mail.ru")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
IMAP_HOST = os.getenv("IMAP_HOST", "imap.mail.ru")
IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))
SENDER_EMAIL = os.getenv("SMTP_USER", "advantaz@mail.ru")
SENDER_PASSWORD = os.getenv("SMTP_PASSWORD", "")

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,10}")
BOUNCE_MARKERS = ("mailer-daemon", "postmaster", "undelivered", "delivery status", "не доставлено", "failure notice")

def check_mail_connection() -> dict:
    if not SENDER_PASSWORD:
        return {"ok": False, "error": "Не задан SMTP_PASSWORD в .env"}
    res = {"smtp": False, "imap": False, "email": SENDER_EMAIL}
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            res["smtp"] = True
        with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as imap:
            imap.login(SENDER_EMAIL, SENDER_PASSWORD)
            imap.select("INBOX")
            res["imap"] = True
        res["ok"] = True
    except Exception as exc:
        res["ok"] = False
        res["error"] = str(exc)
    return res

def scan_bounces_and_update_db(limit_msgs: int = 80) -> dict:
    conn_test = check_mail_connection()
    if not conn_test.get("ok"):
        print(f"❌ [Проверка почты] Ошибка подключения: {conn_test.get('error')}", flush=True)
        return conn_test

    bounced_emails: set[str] = set()
    with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as imap:
        imap.login(SENDER_EMAIL, SENDER_PASSWORD)
        imap.select("INBOX")
        typ, data = imap.search(None, "ALL")
        if typ == "OK" and data and data[0]:
            msg_ids = data[0].split()[-limit_msgs:]
            for mid in msg_ids:
                t_f, msg_data = imap.fetch(mid, "(RFC822)")
                if t_f != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                msg = email.message_from_bytes(msg_data[0][1])
                subj = str(msg.get("Subject", "")).lower()
                sender = str(msg.get("From", "")).lower()
                if not any(m in subj or m in sender for m in BOUNCE_MARKERS):
                    continue
                body = msg.as_string()
                for addr in EMAIL_RE.findall(body):
                    low = addr.lower()
                    if low != SENDER_EMAIL.lower() and not low.startswith(("mailer-daemon", "postmaster")):
                        bounced_emails.add(low)

    marked = 0
    if DB_PATH.exists():
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        for bad_em in bounced_emails:
            cur.execute(
                "UPDATE companies SET sent_error = 'Bounce: недоставка (Mail.ru)' WHERE LOWER(email) LIKE ? AND COALESCE(sent_error, '') = ''",
                (f"%{bad_em}%",),
            )
            marked += cur.rowcount
        conn.commit()
        export_sent_report(conn)
        conn.close()

    print(f"✅ [Проверка Mail.ru] SMTP/IMAP OK | Найдено отскоков: {len(bounced_emails)} | Обновлено в БД: {marked}", flush=True)
    return {"ok": True, "bounces_found": len(bounced_emails), "db_marked": marked}

if __name__ == "__main__":
    scan_bounces_and_update_db()
