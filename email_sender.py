import imaplib
import logging
import os
import random
import smtplib
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from email.header import Header
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path
from dotenv import load_dotenv
from email_report import export_sent_report

load_dotenv()
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"
ATTACHMENT_PATH = BASE_DIR / "attachments" / "КП АДВАНТАЖ.pdf"

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.mail.ru")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
IMAP_HOST = os.getenv("IMAP_HOST", "imap.mail.ru")
IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))

SENDER_EMAIL = os.getenv("SMTP_USER", "advantaz@mail.ru")
SENDER_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SENDER_NAME = os.getenv("SENDER_NAME", "ГК «Дальневосточный фасад»")

KHABAROVSK_TZ = timezone(timedelta(hours=10))
WORK_HOUR_START = 10
WORK_HOUR_END = 18


def _is_working_hours() -> bool:
    now_khv = datetime.now(KHABAROVSK_TZ)
    return WORK_HOUR_START <= now_khv.hour < WORK_HOUR_END


def _ensure_sent_columns(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(companies)")
    cols = {row[1] for row in cur.fetchall()}
    if "email_sent" not in cols:
        cur.execute("ALTER TABLE companies ADD COLUMN email_sent INTEGER DEFAULT 0")
    if "sent_at" not in cols:
        cur.execute("ALTER TABLE companies ADD COLUMN sent_at TEXT")
    if "sent_error" not in cols:
        cur.execute("ALTER TABLE companies ADD COLUMN sent_error TEXT")
    conn.commit()


def _find_sent_folder(imap: imaplib.IMAP4_SSL) -> str:
    typ, folders = imap.list()
    if typ == "OK" and folders:
        for raw in folders:
            decoded = raw.decode("utf-8", errors="ignore")
            if "\\Sent" in decoded or "Отправленные" in decoded or '"Sent"' in decoded:
                parts = decoded.split(' "/" ')
                if len(parts) == 2:
                    return parts[1].strip()
    return '"&BB4EQgQ,BEAEMAQyBDsENQQ9BD0ESwQ1-"'


def save_to_imap_sent(raw_message: bytes) -> bool:
    if not SENDER_PASSWORD:
        return False
    try:
        with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as imap:
            imap.login(SENDER_EMAIL, SENDER_PASSWORD)
            sent_folder = _find_sent_folder(imap)
            imap.append(sent_folder, "\\Seen", imaplib.Time2Internaldate(time.time()), raw_message)
        return True
    except Exception:
        return False


def build_message(recipient_email: str, company_name: str, city: str) -> MIMEMultipart:
    msg = MIMEMultipart()
    msg["From"] = formataddr((str(Header(SENDER_NAME, "utf-8")), SENDER_EMAIL))
    msg["To"] = recipient_email
    msg["Reply-To"] = SENDER_EMAIL
    subject = f"Поставка комплектующих для навесных фасадов (НВФ) — для {company_name} ({city})"
    msg["Subject"] = str(Header(subject, "utf-8"))
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=SENDER_EMAIL.split("@")[-1])

    body = (
        f"Добрый день, коллеги из {company_name}!\n\n"
        f"Меня зовут Андрей, представляю ГК «Дальневосточный фасад» (г. Хабаровск). "
        f"Мы производим и поставляем сертифицированные комплектующие и подсистемы для навесных вентилируемых фасадов (НВФ) "
        f"на строительные объекты в г. {city}.\n\n"
        f"Подробный прайс и технические решения прикрепил во вложении (PDF).\n"
        f"Если у вас сейчас в работе или в планах есть фасадные объекты — просто ответьте на это письмо "
        f"(можно сразу прислать спецификацию или контакты отдела снабжения), и я лично подготовлю расчёт.\n\n"
        f"С уважением,\nАндрей | {SENDER_NAME}\nПрямая почта для связи: {SENDER_EMAIL}\n"
    )
    msg.attach(MIMEText(body, "plain", "utf-8"))

    if ATTACHMENT_PATH.exists():
        with open(ATTACHMENT_PATH, "rb") as f:
            part = MIMEApplication(f.read(), Name=ATTACHMENT_PATH.name)
        part["Content-Disposition"] = f'attachment; filename="{ATTACHMENT_PATH.name}"'
        msg.attach(part)
    else:
        print(f"⚠️ [Mail.ru] Вложение не найдено: {ATTACHMENT_PATH}", flush=True)
    return msg


def send_test_to_self() -> dict:
    if not SENDER_PASSWORD:
        print("❌ [Mail.ru] Ошибка: не задан SMTP_PASSWORD в файле .env!", flush=True)
        return {"ok": False, "error": "no_password"}
    print(f"⏳ [Mail.ru] Отправляю тестовое письмо строго себе -> {SENDER_EMAIL}...", flush=True)
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            msg = build_message(SENDER_EMAIL, "Тестовая строительная компания", "Хабаровск")
            raw_bytes = msg.as_bytes()
            smtp.sendmail(SENDER_EMAIL, [SENDER_EMAIL], raw_bytes)
            save_to_imap_sent(raw_bytes)
        print(f"✅ [Mail.ru] Тестовое письмо успешно доставлено только вам ({SENDER_EMAIL})! Проверьте папку Входящие.", flush=True)
        return {"ok": True, "recipient": SENDER_EMAIL}
    except Exception as exc:
        print(f"❌ [Mail.ru] Ошибка тестовой отправки: {exc}", flush=True)
        return {"ok": False, "error": str(exc)}

def send_commercial_proposals(limit: int = 50, ignore_schedule: bool = True) -> dict:
    if not ignore_schedule and not _is_working_hours():
        now_str = datetime.now(KHABAROVSK_TZ).strftime("%H:%M")
        print(f"⚠️ [Mail.ru] Рассылка остановлена: сейчас {now_str} ХБР (вне окна {WORK_HOUR_START:02d}:00-{WORK_HOUR_END:02d}:00)", flush=True)
        return {"sent": 0, "errors": 0, "skipped": "outside_working_hours"}
    if not SENDER_PASSWORD:
        print("❌ [Mail.ru] Ошибка: не задан SMTP_PASSWORD в файле .env!", flush=True)
        return {"sent": 0, "errors": 0, "skipped": "no_password"}
    if not DB_PATH.exists():
        print(f"❌ [Mail.ru] Ошибка: база данных не найдена ({DB_PATH})", flush=True)
        return {"sent": 0, "errors": 0, "skipped": "no_db"}

    conn = sqlite3.connect(DB_PATH)
    _ensure_sent_columns(conn)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rowid, name, city, email
        FROM companies
        WHERE email IS NOT NULL AND TRIM(email) != ''
          AND (email_sent IS NULL OR email_sent = 0)
          AND (sent_error IS NULL OR sent_error = '')
        ORDER BY rowid ASC
        LIMIT ?
        """,
        (limit,),
    )
    targets = cur.fetchall()
    if not targets:
        print("⚠️ [Mail.ru] Нет новых компаний с email для отправки КП (проверьте базу или сбросьте ошибки).", flush=True)
        export_sent_report(conn)
        conn.close()
        return {"sent": 0, "errors": 0, "skipped": "no_targets"}

    print(f"⏳ [Mail.ru] Найдено {len(targets)} компаний для рассылки. Подключаюсь к {SMTP_HOST}:{SMTP_PORT} ({SENDER_EMAIL})...", flush=True)
    sent_count = 0
    err_count = 0
    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            print("✅ [Mail.ru] Авторизация SMTP успешна! Начинаю отправку...", flush=True)
            for comp_id, name, city, raw_emails in targets:
                if not ignore_schedule and not _is_working_hours():
                    print("⏸ [Mail.ru] Достигнут конец рабочего времени (18:00 ХБР), остановка рассылки.", flush=True)
                    break
                recipient = raw_emails.split(",")[0].split(";")[0].strip()
                if "@" not in recipient:
                    continue
                now_khv = datetime.now(KHABAROVSK_TZ).strftime("%Y-%m-%d %H:%M:%S")
                try:
                    msg = build_message(recipient, name or "Партнёр", city or "")
                    raw_bytes = msg.as_bytes()
                    smtp.sendmail(SENDER_EMAIL, [recipient], raw_bytes)
                    save_to_imap_sent(raw_bytes)
                    cur.execute("UPDATE companies SET email_sent = 1, sent_at = ?, sent_error = NULL WHERE rowid = ?", (now_khv, comp_id))
                    conn.commit()
                    sent_count += 1
                    print(f"✅ [{sent_count}/{len(targets)}] Отправлено КП -> {recipient} ({name}, {city})", flush=True)
                    time.sleep(random.uniform(8.0, 16.0))
                except Exception as send_err:
                    err_count += 1
                    cur.execute("UPDATE companies SET sent_error = ?, sent_at = ? WHERE rowid = ?", (str(send_err)[:200], now_khv, comp_id))
                    conn.commit()
                    print(f"❌ [Mail.ru] Ошибка отправки на {recipient}: {send_err}", flush=True)
    except Exception as conn_err:
        print(f"❌ [Mail.ru] Сбой подключения к SMTP {SMTP_HOST}: {conn_err}", flush=True)
        return {"sent": sent_count, "errors": err_count + 1, "error": str(conn_err)}
    finally:
        export_sent_report(conn)
        conn.close()
    return {"sent": sent_count, "errors": err_count}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    print("Результат рассылки:", send_commercial_proposals(limit=50))
