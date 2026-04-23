# Bank of England — Gilt Operations Data Downloader

Automated pipeline that downloads gilt purchase and sales operational results from the Bank of England website.

## What It Does

1. Navigates to the [Bank of England Results and Usage Data](https://www.bankofengland.co.uk/markets/bank-of-england-market-operations-guide/results-and-usage-data) page
2. Accepts cookie consent
3. Downloads two Excel files:
   - `gilt-purchase-operational-results.xlsx` (Gilt purchase operational results)
   - `gilt-sales-time-series.xlsx` (Gilt sales operational results)
4. Renames files with the current date: `<filename>_YYYY-MM-DD.xlsx`
5. Saves to a timestamped output folder and a `latest` folder

## Project Structure

```
Bank_of_England/
├── config.py          # Configuration: URLs, paths, selectors, targets
├── scraper.py         # Selenium stealth browser automation
├── orchestrator.py    # Pipeline orchestration: download -> rename -> save
├── main.py            # Entry point
├── downloads/         # Raw downloaded files (timestamped subfolders)
│   └── YYYYMMDD_HHMMSS/
├── output/            # Final renamed output files
│   ├── YYYYMMDD_HHMMSS/   # Timestamped run folder
│   └── latest/             # Always contains the most recent files
└── Project_information/    # Reference documentation
```

## Usage

```bash
python main.py
```

## Output

Each run produces:

```
output/
├── 20260423_103924/
│   ├── gilt-purchase-operational-results_2026-04-23.xlsx
│   └── gilt-sales-time-series_2026-04-23.xlsx
└── latest/
    ├── gilt-purchase-operational-results_2026-04-23.xlsx
    └── gilt-sales-time-series_2026-04-23.xlsx
```

## Dependencies

All packages are pre-installed in the Docker image:

- `selenium`
- `selenium-stealth`
- Python 3.11 standard library

## Environment

- **Development**: Windows (uses `winreg` for Chrome version detection)
- **Production**: Docker container on Linux Ubuntu (uses CLI fallback for Chrome detection)
- Browser runs in headless mode (`--headless=new`)

## Configuration

Key settings in `config.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `HEADLESS_MODE` | `True` | Run Chrome in headless mode |
| `WAIT_TIMEOUT` | `60` | Max wait time for page elements (seconds) |
| `DOWNLOAD_WAIT_TIME` | `120` | Max wait time for file downloads (seconds) |
| `PAGE_LOAD_DELAY` | `5` | Delay after initial page load (seconds) |

## Adding New Download Targets

To download additional files from the same page, add entries to `DOWNLOAD_TARGETS` in `config.py`:

```python
DOWNLOAD_TARGETS = [
    {
        'search_text': 'Link text to search for on the page',
        'original_name': 'original-filename.xlsx',
        'output_name': f'original-filename_{DATE_SUFFIX}.xlsx',
    },
]
```

The scraper dynamically searches `<a>` tags for the `search_text` and verifies the href contains `.xlsx` before clicking.
