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
├── chrome_profile/
│   ├── BrowserMetrics/
│   │   └── BrowserMetrics-6B1B5F54-A48.pma
│   ├── component_crx_cache/
│   ├── Crashpad/
│   │   ├── attachments/
│   │   └── settings.dat
│   ├── Default/
│   │   ├── AutofillAiModelCache/
│   │   │   ├── LOCK
│   │   │   └── LOG
│   │   ├── AutofillStrikeDatabase/
│   │   │   ├── LOCK
│   │   │   └── LOG
│   │   ├── blob_storage/
│   │   │   └── ceac1fa6-1a51-4407-8507-f20d265f2fb2/
│   │   ├── BudgetDatabase/
│   │   │   ├── LOCK
│   │   │   └── LOG
│   │   ├── Cache/
│   │   │   ├── Cache_Data/
│   │   │   └── No_Vary_Search/
│   │   ├── chrome_cart_db/
│   │   │   ├── LOCK
│   │   │   └── LOG
│   │   ├── ClientCertificates/
│   │   │   ├── LOCK
│   │   │   └── LOG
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
│   │   │   └── LOG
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
│   │   │   └── LOG
│   │   ├── discounts_db/
│   │   │   ├── LOCK
│   │   │   └── LOG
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
│   │   │   └── LOG
│   │   ├── PersistentOriginTrials/
│   │   │   ├── LOCK
│   │   │   └── LOG
│   │   ├── Segmentation Platform/
│   │   │   ├── SegmentInfoDB/
│   │   │   │   ├── LOCK
│   │   │   │   └── LOG
│   │   │   ├── SignalDB/
│   │   │   │   ├── LOCK
│   │   │   │   └── LOG
│   │   │   └── SignalStorageConfigDB/
│   │   │       ├── LOCK
│   │   │       └── LOG
│   │   ├── Session Storage/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── MANIFEST-000001
│   │   ├── Sessions/
│   │   │   ├── Session_13441429591091938
│   │   │   └── Tabs_13441429593313535
│   │   ├── Sessions_Encrypted/
│   │   │   ├── Session_13441429591093220
│   │   │   └── Tabs_13441429593318498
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
│   │   │   │   └── MANIFEST-000001
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── MANIFEST-000001
│   │   ├── Site Characteristics Database/
│   │   │   ├── 000003.log
│   │   │   ├── CURRENT
│   │   │   ├── LOCK
│   │   │   ├── LOG
│   │   │   └── MANIFEST-000001
│   │   ├── Sync Data/
│   │   │   └── LevelDB/
│   │   │       ├── 000003.log
│   │   │       ├── CURRENT
│   │   │       ├── LOCK
│   │   │       ├── LOG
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
│   ├── preview.csv
│   └── preview.xlsx
├── builders.csv
├── builders.db-shm
├── builders.db-wal
├── builders.xlsx
├── card_scraper.py
├── config.py
├── contacts_enricher.py
├── email_report.py
├── email_sender.py
├── mail_template.txt
├── main.py
├── parser_2gis.py
├── parser_yandex.py
├── README.md
├── requirements.txt
├── reset_tashkent.py
├── run.log
└── storage.py
```
