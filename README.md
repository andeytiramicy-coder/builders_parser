# Builders Parser — B2B Data Pipeline & Outreach Suite

![Stack](https://shields.ioPython-ETL-3776AB?logo=python&logoColor=white) ![Type](https://shields.ioExport-XLSX_CSV-217346) ![Build](https://shields.iobuild-passing-brightgreen)

Automated B2B directory extraction and contact enrichment pipeline with DNS/MX validation and structured Excel/CSV export.

## Key Features

- **Two-Stage Enrichment** — extracts directory records and crawls company websites.
- **MX Mail Verification** — validates domain mail exchangers before export.
- **Clean Reporting** — deduplicated Excel and CSV output pipelines.

## System Architecture

| Module | Responsibility |
| :--- | :--- |
| `main.py` | Pipeline orchestrator and desktop runner |
| `parsers/` | Multi-region directory extractors |
| `contacts_enricher.py` | Async website crawler and DNS/MX validator |
| `storage.py` | SQLite deduplication and state persistence |

## Quick Start

```bash
git clone https://github.combuilders_parser.git
cd builders_parser
python main.py
```
