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
│   ├── 01_ КАТАЛОГ А-SYS 30.09.2026.pdf
│   └── КП АДВАНТАЖ.pdf
├── exports/
│   ├── builders.csv
│   ├── builders_20261210_152434.xlsx
│   ├── preview.csv
│   ├── preview.xlsx
│   └── ~$builders_20261210_152434.xlsx
├── builders.csv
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
└── storage.py
```
