# Builders Parser (2ГИС + Яндекс Карты)

Парсер строительных компаний для сбора контактов и подготовки базы под рассылку.

## Покрытие
- **2ГИС (`2gis.kz`, `2gis.uz`, `2gis.kg`):** Казахстан, Узбекистан, Киргизия.
- **Яндекс Карты:** Крым, ДНР, ЛНР, Запорожская область.

## Установка и запуск
```bash
pip install -r requirements.txt
playwright install chromium
python main.py

## 📂 Архитектура проекта

```text
builders_parser/
├── attachments/
│   └── КП АДВАНТАЖ.pdf
├── exports/
│   ├── builders.csv
│   ├── builders_20261210_152434.xlsx
│   ├── preview.csv
│   └── preview.xlsx
├── builders.csv
├── builders.db-shm
├── builders.db-wal
├── builders.xlsx
├── card_scraper.py
├── config.py
├── contacts_enricher.py
├── email_sender.py
├── mail_template.txt
├── main.py
├── parser_2gis.py
├── parser_yandex.py
├── README.md
├── requirements.txt
├── reset_tashkent.py
└── storage.py
```
