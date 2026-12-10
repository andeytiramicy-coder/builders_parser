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
├── exports/
│   ├── builders.csv
│   ├── preview.csv
│   └── preview.xlsx
├── builders.csv
├── builders.db-journal
├── builders.xlsx
├── card_scraper.py
├── config.py
├── contacts_enricher.py
├── main.py
├── parser_2gis.py
├── parser_yandex.py
├── README.md
├── requirements.txt
└── storage.py
```
