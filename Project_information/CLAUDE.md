# Bank of England Runbook — CLAUDE.md

## Purpose

Downloads two Excel files from the Bank of England website:
- **Gilt purchase operational results** (`gilt-purchase-operational-results.xlsx`)
- **Gilt sales operational results** (`gilt-sales-time-series.xlsx`)

No data extraction or transformation — just download, rename with date suffix, and save.

## Source URL

```
https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/results-and-usage-data
```

The site loads dynamically. Download links are inside `<li class="list-links__item">` elements with `<a class="list-links__link icon-download">` tags. The href paths are relative (e.g. `/-/media/boe/files/markets/asset-purchase-facility/gilt-purchase-operational-results.xlsx`).

## Architecture

Follows the SIMBA Automation Pipeline standard structure (same as `Runbook_RELPRCLVLINDX`):

```
Bank_of_England/
├── config.py          ← all constants, paths, selectors, download targets
├── scraper.py         ← Selenium stealth browser automation + file download
├── orchestrator.py    ← wires download → rename → save pipeline
├── main.py            ← entry point: python main.py
├── downloads/         ← raw downloads (timestamped subfolders per run)
├── output/            ← renamed output files
│   ├── YYYYMMDD_HHMMSS/  ← timestamped subfolder per run
│   └── latest/            ← always holds the most recent files
└── Project_information/   ← reference docs, sample HTML, images
```

No `extractor.py` or `file_generator.py` — this runbook only downloads files, no parsing needed.

## Pipeline Flow

1. **scraper.py** `download()` → navigates to the Bank of England page using Selenium stealth
2. Clicks "Accept recommended cookies" button (`button.cookie__button[data-cookie="analytics"]`)
3. Dynamically searches all `<a>` tags for text matching "Gilt purchase operational results" and "Gilt sales operational results", verifies `.xlsx` in href, clicks to trigger download
4. Waits for both `.xlsx` files to appear in the download directory (polls for completion, checks no `.crdownload`/`.tmp` partials remain)
5. **orchestrator.py** `_rename_and_save()` → matches downloaded files to targets by filename, renames to `<name>_YYYY-MM-DD.xlsx`, copies to both timestamped output folder and `output/latest/`

## Key Config Values

| Setting | Value |
|---------|-------|
| `HEADLESS_MODE` | `True` (always — Docker has no display) |
| `WAIT_TIMEOUT` | 60s |
| `DOWNLOAD_WAIT_TIME` | 120s |
| `COOKIE_ACCEPT_SELECTOR` | `button.cookie__button[data-cookie="analytics"]` |
| `DATE_SUFFIX` format | `YYYY-MM-DD` |
| `RUN_TIMESTAMP` format | `YYYYMMDD_HHMMSS` |

## Download Targets (defined in config.py)

| Search Text | Original Filename | Output Filename |
|------------|-------------------|-----------------|
| Gilt purchase operational results | `gilt-purchase-operational-results.xlsx` | `gilt-purchase-operational-results_YYYY-MM-DD.xlsx` |
| Gilt sales operational results | `gilt-sales-time-series.xlsx` | `gilt-sales-time-series_YYYY-MM-DD.xlsx` |

## Runtime Environment

- Developed on **Windows**, runs in **Docker (Linux Ubuntu)**
- `winreg` used for Chrome version detection on Windows, with Linux CLI fallback
- All paths use `os.path.join()` — no hardcoded separators
- Entry point: `python main.py`
- Docker mounts: script folder → `/app`, output → `/app/output`

## Cookie Handling

The site shows a cookie consent banner on first visit:
```html
<div class="cookie-notice is-visible">
  <button type="button" class="cookie__button btn btn-default" data-cookie="analytics">
    Accept recommended cookies
  </button>
</div>
```
The scraper clicks "Accept recommended cookies". If the banner doesn't appear (timeout), it continues silently.

## Logging

- Uses `logging.basicConfig(stream=sys.stdout)` — no custom logger setup files
- Unicode arrows (`→`) replaced with `->` to avoid Windows cp1252 encoding errors
- Third-party loggers (selenium, urllib3) silenced to WARNING level

## Important Constraints

- No `requirements.txt` — all packages pre-installed in Docker image
- No timestamps in output filenames (date suffix `_YYYY-MM-DD` is part of the name, not a timestamp)
- `HEADLESS_MODE` must stay `True`
- Never use `os.getcwd()` — always `os.path.dirname(os.path.abspath(__file__))`
- Download links are found dynamically by text content, not hardcoded hrefs (site structure may change)
