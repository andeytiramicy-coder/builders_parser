import logging
import sqlite3
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "sent_report.xlsx"


def export_sent_report(conn: sqlite3.Connection, out_path: Path = REPORT_PATH) -> Path:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT rowid, name, city, email, phones, website, sent_at, sent_error
        FROM companies
        WHERE email_sent = 1 OR (sent_error IS NOT NULL AND sent_error != '')
        ORDER BY sent_at DESC, rowid DESC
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
        r_id, name, city, email, phones, site, sent_at, sent_err = row
        status = f"Ошибка: {sent_err}" if sent_err else "Отправлено"
        ws.append([r_id, name or "", city or "", email or "", phones or "", site or "", sent_at or "", status])

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 48)

    wb.save(out_path)
    logger.info("Отчёт отправленных писем сохранён: %s (%d записей)", out_path, len(rows))
    return out_path
