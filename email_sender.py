import imaplib
import logging
import os
import random
import smtplib
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from email.header import Header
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
    msg["Reply-To"] = "advantaz@mail.ru"
    subject = f"Проектирование и поставка комплектующих для навесных фасадных систем (A-SYS) — {company_name}"
    msg["Subject"] = str(Header(subject, "utf-8"))
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=SENDER_EMAIL.split("@")[-1])

    body = (
        f"Добрый день, коллеги ({company_name})!\n\n"
        "Проектирование и поставка комплектующих для навесных фасадных систем\n"
        "Группа компаний «Дальневосточный фасад»\n\n"
        "Фасадные решения для современных строительных проектов\n"
        "Предлагаем сотрудничество в области проектирования и комплектации объектов навесными фасадными системами.\n\n"
        "Мы объединяем проектные услуги и поставку комплектующих для фасадных подсистем, помогая строительным компаниям "
        "организовать процесс комплектации объектов и подобрать решения с учётом проектных требований.\n\n"
        "Наше направление — собственная фасадная система Advanced-System (A-SYS) и комплектующие для устройства навесных фасадов.\n\n"
        "Наши направления работы:\n"
        "1. Проектирование фасадных систем\n"
        "- Разработка базовых проектов фасадных систем.\n"
        "- Проработка конструктивных решений в соответствии с исходными данными объекта.\n"
        "- Подготовка проектной документации для дальнейшей реализации фасадных работ.\n\n"
        "2. Расчёт облицовочных материалов\n"
        "- Расчёт раскроя облицовочного материала.\n"
        "- Подготовка расчётных данных для планирования комплектации объекта.\n"
        "- Снижение риска ошибок при определении потребности в материалах за счёт предварительной проработки раскладки.\n\n"
        "3. Поставка комплектующих для фасадных подсистем\n"
        "- Кронштейны различных типоразмеров, вертикальные и межэтажные профили, элементы подсистемы Advanced-System (A-SYS) из оцинкованной стали с полимерным покрытием.\n\n"
        "4. Комплектация объектов\n"
        "Подбираем состав поставки с учётом проектных решений, спецификаций и потребностей строительного объекта. Условия поставки согласовываются индивидуально.\n\n"
        "Почему стоит сотрудничать с нами:\n"
        "- Комплексный подход: проектирование, расчёт раскроя и поставка комплектующих в одном окне.\n"
        "- Собственная фасадная система Advanced-System (A-SYS) и подбор под конкретный объект.\n"
        "- Работаем с застройщиками, подрядчиками, фасадными организациями и проектировщиками на индивидуальных условиях.\n\n"
        "География сотрудничества:\n"
        "Регионы России и страны ближнего зарубежья (Казахстан, Узбекистан, Республика Татарстан, ДНР, ЛНР и другие регионы по согласованию). "
        "Производство расположено в Екатеринбурге.\n\n"
        "Опыт реализации объектов:\n"
        "ЖК «Восточный луч», ЖК «Амурский», ЖК «Голландский квартал», ЖК «Шилкинский», ЖК «Фьорд», "
        "таунхаус-квартал «Культура.Клуб», ЖК «Андерсен», ЖК «Берег. Просторы», ЖК «Победа».\n\n"
        "Предлагаем обсудить сотрудничество:\n"
        "1. Напишите мне на почту, если тема актуальна для ваших объектов.\n"
        "2. Я вышлю презентацию, технические решения и каталоги по системе A-SYS для ознакомления.\n"
        "3. На основании вашей проектной документации или спецификации подготовим индивидуальный расчёт и коммерческое предложение.\n\n"
        "Если предложение заинтересовало — напишите мне на advantaz@mail.ru, я пришлю все файлы для ознакомления.\n"
    )
    msg.attach(MIMEText(body, "plain", "utf-8"))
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

    cur.execute("SELECT email FROM companies WHERE email_sent = 1 AND email IS NOT NULL")
    already_sent_emails: set[str] = set()
    for (em_str,) in cur.fetchall():
        for part in str(em_str).replace(";", ",").split(","):
            clean_em = part.strip().lower()
            if "@" in clean_em:
                already_sent_emails.add(clean_em)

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

    print(f"⏳ [Mail.ru] Найдено {len(targets)} записей (уникальных отправленных ранее: {len(already_sent_emails)}). Подключаюсь к {SMTP_HOST}:{SMTP_PORT}...", flush=True)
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
                rec_low = recipient.lower()
                if "@" not in rec_low:
                    continue
                now_khv = datetime.now(KHABAROVSK_TZ).strftime("%Y-%m-%d %H:%M:%S")
                if rec_low in already_sent_emails:
                    cur.execute("UPDATE companies SET sent_error = 'Дубликат email (уже отправлено ранее)', sent_at = ? WHERE rowid = ?", (now_khv, comp_id))
                    conn.commit()
                    print(f"⏭ [Mail.ru] Пропуск дубликата -> {recipient} ({name})", flush=True)
                    continue
                try:
                    msg = build_message(recipient, name or "Партнёр", city or "")
                    raw_bytes = msg.as_bytes()
                    smtp.sendmail(SENDER_EMAIL, [recipient], raw_bytes)
                    save_to_imap_sent(raw_bytes)
                    already_sent_emails.add(rec_low)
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
