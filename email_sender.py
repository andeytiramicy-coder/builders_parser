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
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

load_dotenv()

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "builders.db"
ATTACHMENT_PATH = BASE_DIR / "attachments" / "КП АДВАНТАЖ.pdf"
REPORT_PATH = BASE_DIR / "sent_report.xlsx"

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
            imap.append(
                sent_folder,
                "\\Seen",
                imaplib.Time2Internaldate(time.time()),
                raw_message,
            )
        return True
    except Exception as e:
        logger.warning("Не удалось сохранить копию в IMAP Sent: %s", e)
        return False


def build_message(recipient_email: str, company_name: str, city: str) -> MIMEMultipart:
    msg = MIMEMultipart()
    msg["From"] = formataddr((str(Header(SENDER_NAME, "utf-8")), SENDER_EMAIL))
    msg["To"] = recipient_email
    subject = f"Проектирование и поставка комплектующих для навесных фасадных систем — {SENDER_NAME} ({company_name}, {city})"
    msg["Subject"] = str(Header(subject, "utf-8"))
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=SENDER_EMAIL.split("@")[-1])

    body = (
        f"Добрый день, коллеги ({company_name})!\n\n"
        f"Группа компаний «Дальневосточный фасад» (г. Хабаровск) предлагает комплексное сотрудничество "
        f"по проектированию и поставке сертифицированных комплектующих для навесных вентилируемых фасадных систем (НВФ) "
        f"на ваши строительные объекты в г. {city}.\n\n"
        f"Во вложении направляем актуальное коммерческое предложение с техническими решениями и условиями поставки.\n"
        f"Будем рады обсудить текущие и планируемые проекты.\n\n"
        f"С уважением,\n"
        f"{SENDER_NAME}\n"
        f"Тел. / Почта: {SENDER_EMAIL}\n"
    )
    msg.attach(MIMEText(body, "plain", "utf-8"))

    if ATTACHMENT_PATH.exists():
        with open(ATTACHMENT_PATH, "rb") as f:
            part = MIMEApplication(f.read(), Name=ATTACHMENT_PATH.name)
        part["Content-Disposition"] = f'attachment; filename="{ATTACHMENT_PATH.name}"'
        msg.attach(part)
    else:
        logger.warning("Файл вложения не найден: %s", ATTACHMENT_PATH)

    return msg


def export_sent_report(conn: sqlite3.Connection, out_path: Path = REPORT_PATH) -> Path:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, name, city, email, phone, website, sent_at, sent_error
        FROM companies
        WHERE email_sent = 1 OR (sent_error IS NOT NULL AND sent_error != '')
        ORDER BY sent_at DESC, id DESC
        """
    )
    rows = cur.fetchall()

    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт по рассылке"

    headers = ["ID", "Компания", "Город", "Email", "Телефон", "Сайт", "Дата отправки (ХБР)", "Статус / Ошибка"]
    ws.append(headers)

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for row in rows:
        r_id, name, city, email, phone, site, sent_at, sent_err = row
        status = f"Ошибка: {sent_err}" if sent_err else "Отправлено"
        ws.append([r_id, name or "", city or "", email or "", phone or "", site or "", sent_at or "", status])

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 48)

    wb.save(out_path)
    logger.info("Отчёт отправленных писем сохранён: %s (%d записей)", out_path, len(rows))
    return out_path


def send_commercial_proposals(limit: int = 50, ignore_schedule: bool = False) -> dict:
    if not ignore_schedule and not _is_working_hours():
        now_str = datetime.now(KHABAROVSK_TZ).strftime("%H:%M")
        logger.info("Вне рабочего окна рассылки (сейчас %s ХБР, окно %02d:00-%02d:00)", now_str, WORK_HOUR_START, WORK_HOUR_END)
        return {"sent": 0, "errors": 0, "skipped": "outside_working_hours"}

    if not SENDER_PASSWORD:
        logger.error("Не задан SMTP_PASSWORD в .env")
        return {"sent": 0, "errors": 0, "skipped": "no_password"}

    if not DB_PATH.exists():
        logger.error("База данных не найдена: %s", DB_PATH)
        return {"sent": 0, "errors": 0, "skipped": "no_db"}

    conn = sqlite3.connect(DB_PATH)
    _ensure_sent_columns(conn)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, name, city, email
        FROM companies
        WHERE email IS NOT NULL AND TRIM(email) != ''
          AND (email_sent IS NULL OR email_sent = 0)
          AND (sent_error IS NULL OR sent_error = '')
        ORDER BY id ASC
        LIMIT ?
        """,
        (limit,),
    )
    targets = cur.fetchall()

    if not targets:
        logger.info("Нет новых компаний с email для отправки КП.")
        export_sent_report(conn)
        conn.close()
        return {"sent": 0, "errors": 0}

    sent_count = 0
    err_count = 0

    try:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)

            for comp_id, name, city, raw_emails in targets:
                if not ignore_schedule and not _is_working_hours():
                    logger.info("Достигнут конец рабочего времени (18:00 ХБР), остановка рассылки.")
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

                    cur.execute(
                        "UPDATE companies SET email_sent = 1, sent_at = ?, sent_error = NULL WHERE id = ?",
                        (now_khv, comp_id),
                    )
                    conn.commit()
                    sent_count += 1
                    logger.info("[%d/%d] Отправлено КП -> %s (%s, %s)", sent_count, len(targets), recipient, name, city)

                    time.sleep(random.uniform(8.0, 16.0))
                except Exception as send_err:
                    err_count += 1
                    cur.execute(
                        "UPDATE companies SET sent_error = ?, sent_at = ? WHERE id = ?",
                        (str(send_err)[:200], now_khv, comp_id),
                    )
                    conn.commit()
                    logger.error("Ошибка отправки на %s: %s", recipient, send_err)
    finally:
        export_sent_report(conn)
        conn.close()

    return {"sent": sent_count, "errors": err_count}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    res = send_commercial_proposals(limit=50)
    print("Результат рассылки:", res)
