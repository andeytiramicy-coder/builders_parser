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

## 📂 Архитектура проекта

```text
builders_parser/
├── attachments/
├── chrome_profile/
│   ├── BrowserMetrics/
│   │   └── BrowserMetrics-6B1E09CC-3410.pma
│   ├── component_crx_cache/
│   ├── Crashpad/
│   │   ├── attachments/
│   │   └── settings.dat
│   ├── Default/
│   │   ├── AutofillAiModelCache/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── AutofillStrikeDatabase/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── blob_storage/
│   │   │   └── 8d470209-8a5c-4875-8f8d-a589c7fbabc9/
│   │   ├── BudgetDatabase/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── Cache/
│   │   │   ├── Cache_Data/
│   │   │   └── No_Vary_Search/
│   │   ├── chrome_cart_db/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── ClientCertificates/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── Code Cache/
│   │   │   ├── js/
│   │   │   │   ├── index-dir/
│   │   │   │   │   └── the-real-index
│   │   │   │   └── index
│   │   │   └── wasm/
│   │   │       ├── index-dir/
│   │   │       │   └── the-real-index
│   │   │       └── index
│   │   ├── commerce_subscription_db/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── DawnGraphiteCache/
│   │   │   ├── data_0
│   │   │   ├── data_1
│   │   │   ├── data_2
│   │   │   ├── data_3
│   │   │   └── index
│   │   ├── DawnWebGPUCache/
│   │   │   ├── data_0
│   │   │   ├── data_1
│   │   │   ├── data_2
│   │   │   ├── data_3
│   │   │   └── index
│   │   ├── discount_infos_db/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── discounts_db/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── Extension Rules/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── MANIFEST-000001
│   │   ├── Extension Scripts/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── MANIFEST-000001
│   │   ├── Extension State/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   ├── LOG.old
│   │   │   └── MANIFEST-000001
│   │   ├── GPUCache/
│   │   │   ├── data_0
│   │   │   ├── data_1
│   │   │   ├── data_2
│   │   │   ├── data_3
│   │   │   └── index
│   │   ├── Local Storage/
│   │   │   └── leveldb/
│   │   │       ├── 000003.log
│   │   │       ├── CURRENT
│   │   │       ├── LOCK
│   │   │       ├── LOG
│   │   │       ├── LOG.old
│   │   │       └── MANIFEST-000001
│   │   ├── Network/
│   │   │   ├── Cookies
│   │   │   ├── Cookies-journal
│   │   │   ├── Device Bound Sessions
│   │   │   ├── Device Bound Sessions-journal
│   │   │   ├── Network Persistent State
│   │   │   ├── NetworkDataMigrated
│   │   │   ├── Reporting and NEL
│   │   │   ├── Reporting and NEL-journal
│   │   │   ├── SCT Auditing Pending Reports
│   │   │   ├── Trust Tokens
│   │   │   └── Trust Tokens-journal
│   │   ├── parcel_tracking_db/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── PersistentOriginTrials/
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── LOG.old
│   │   ├── Segmentation Platform/
│   │   │   ├── SegmentInfoDB/
│   │   │   │   ├── LOCK
│   │   │   │   ├── LOG
│   │   │   │   └── LOG.old
│   │   │   ├── SignalDB/
│   │   │   │   ├── LOCK
│   │   │   │   ├── LOG
│   │   │   │   └── LOG.old
│   │   │   └── SignalStorageConfigDB/
│   │   │       ├── LOCK
│   │   │       ├── LOG
│   │   │       └── LOG.old
│   │   ├── Session Storage/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── MANIFEST-000001
│   │   ├── Sessions/
│   │   │   ├── Session_13441429591091938
│   │   │   ├── Session_13441604303053162
│   │   │   ├── Tabs_13441429593313535
│   │   │   └── Tabs_13441604303128812
│   │   ├── Sessions_Encrypted/
│   │   │   ├── Session_13441429591093220
│   │   │   ├── Session_13441604303054983
│   │   │   ├── Tabs_13441429593318498
│   │   │   └── Tabs_13441604303129646
│   │   ├── Shared Dictionary/
│   │   │   ├── cache/
│   │   │   │   ├── index-dir/
│   │   │   │   │   └── the-real-index
│   │   │   │   └── index
│   │   │   ├── db
│   │   │   └── db-journal
│   │   ├── shared_proto_db/
│   │   │   ├── metadata/
│   │   │   │   ├── 000003.log
│   │   │   │   ├── CURRENT
│   │   │   │   ├── LOCK
│   │   │   │   ├── LOG
│   │   │   │   ├── LOG.old
│   │   │   │   └── MANIFEST-000001
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   ├── LOG.old
│   │   │   └── MANIFEST-000001
│   │   ├── Site Characteristics Database/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   ├── LOG.old
│   │   │   └── MANIFEST-000001
│   │   ├── Sync Data/
│   │   │   └── LevelDB/
│   │   │       ├── 000003.log
│   │   │       ├── CURRENT
│   │   │       ├── LOCK
│   │   │       ├── LOG
│   │   │       ├── LOG.old
│   │   │       └── MANIFEST-000001
│   │   ├── Account Web Data
│   │   ├── Account Web Data-journal
│   │   ├── Affiliation Database
│   │   ├── Affiliation Database-journal
│   │   ├── BookmarkMergedSurfaceOrdering
│   │   ├── declarative_performance_observer.db-journal
│   │   ├── DIPS
│   │   ├── Favicons
│   │   ├── Favicons-journal
│   │   ├── heavy_ad_intervention_opt_out.db-journal
│   │   ├── History
│   │   ├── History-journal
│   │   ├── LOCK
│   │   ├── LOG
│   │   ├── LOG.old
│   │   ├── Login Data
│   │   ├── Login Data For Account
│   │   ├── Login Data For Account-journal
│   │   ├── Login Data-journal
│   │   ├── Network Action Predictor
│   │   ├── Network Action Predictor-journal
│   │   ├── Preferences
│   │   ├── PreferredApps
│   │   ├── README
│   │   ├── Secure Preferences
│   │   ├── ServerCertificate
│   │   ├── ServerCertificate-journal
│   │   ├── Shortcuts
│   │   ├── Shortcuts-journal
│   │   ├── Top Sites
│   │   ├── Top Sites-journal
│   │   ├── Web Data
│   │   └── Web Data-journal
│   ├── extensions_crx_cache/
│   │   └── metadata.json
│   ├── GPUPersistentCache/
│   │   └── DawnGraphiteCache/
│   │       └── H6YQ5TM2HOKIUCZZPXX5O5MWUVYT6WII/
│   │           ├── cache.db-wal
│   │           └── cache.journal
│   ├── GrShaderCache/
│   │   ├── data_0
│   │   ├── data_1
│   │   ├── data_2
│   │   ├── data_3
│   │   └── index
│   ├── OptimizationGuideModelsManifest/
│   ├── Safe Browsing/
│   ├── segmentation_platform/
│   │   └── ukm_db
│   ├── ShaderCache/
│   │   ├── data_0
│   │   ├── data_1
│   │   ├── data_2
│   │   ├── data_3
│   │   └── index
│   ├── Last Browser
│   ├── Last Version
│   ├── Local State
│   └── Variations
├── exports/
│   ├── builders.csv
│   ├── builders_20261210_152434.xlsx
│   ├── builders_20261213_125849.xlsx
│   ├── builders_20261214_144018.xlsx
│   ├── mail_ready.csv
│   ├── mail_ready.xlsx
│   ├── preview.csv
│   └── preview.xlsx
├── builders.csv
├── builders.db-shm
├── builders.db-wal
├── builders.xlsx
├── card_scraper.py
├── cities_rf.py
├── config.py
├── contacts_enricher.py
├── email_report.py
├── email_sender.py
├── live_logger.py
├── mail_checker.py
├── mail_template.txt
├── main.py
├── parser_2gis.py
├── parser_yandex.py
├── pipeline_runner.py
├── README.md
├── requirements.txt
├── reset_tashkent.py
├── run.log
├── sent_report.xlsx
└── storage.py
```
