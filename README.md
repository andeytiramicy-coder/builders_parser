🇬🇧 **English** | 🇷🇺 [Русская версия](README.ru.md)

# 📊 Builders Parser — B2B Directory Scraper & Automated Outreach Suite

![Python](https://shields.io)
![Playwright](https://shields.io)
![SQLite](https://shields.io)
![Excel Export](https://shields.io)

A high-speed desktop B2B lead generation and outreach suite built with **Python**. Engineered to harvest construction and contracting business records from **2GIS** and **Yandex Maps**, perform deep two-stage contact enrichment across listing cards and company websites, validate email domains via DNS/MX records, and run personalized SMTP/IMAP email campaigns.

---

### ✨ Key Features

* **🗺 Multi-Region Directory Harvesting (`parser_2gis.py` + `parser_yandex.py`):**
  * Automated traversal across cities in Russia, Kazakhstan, Uzbekistan, Kyrgyzstan, and neighboring regions.
  * Stop-word category filtering and deduplicated persistence into local **SQLite** (`storage.py`).
* **🔎 Two-Stage Deep Contact Enrichment (`card_scraper.py` + `contacts_enricher.py`):**
  * Multi-tab Chromium automation (`Playwright`) intercepting XHR/JSON payloads to extract phone numbers, websites, Telegram handles, and WhatsApp links.
  * Asynchronous website crawler scanning contact/legal pages with DNS/MX mail-exchanger verification.
* **📑 Deduplication & Excel / CSV Reporting (`main.py` + `pipeline_runner.py`):**
  * Phone/email deduplication and one-click export to `exports/builders.xlsx`, `exports/builders.csv`, and `exports/mail_ready.xlsx`.
* **✉️ Automated B2B Email Outreach & Bounce Tracking (`email_sender.py` + `mail_checker.py`):**
  * Personalized commercial proposal delivery via SMTP with sent-history tracking and automated IMAP bounce detection.

---

### ⚡ Quick Start

1. **Clone the repository and install dependencies:**
   git clone https://github.com
   cd builders_parser
   python -m venv .venv
   .venv\Scripts\activate
   pip install playwright openpyxl dnspython requests
   playwright install chromium

2. **Launch the desktop control panel:**
   python main.py

---

### 👤 Author

* **Developer:** Ivan ([https://github.com](https://github.com))
* **Telegram:** [@aoriastra](https://t.me)
