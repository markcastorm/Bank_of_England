# config.py
# Bank of England — Gilt Purchase & Sales Operational Results
# All constants, paths, and settings

import os
from datetime import datetime

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR  = os.path.join(BASE_DIR, 'downloads')
OUTPUT_DIR    = os.path.join(BASE_DIR, 'output')

# ── Timestamped folders ──────────────────────────────────────────────────────
RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')
DATE_SUFFIX   = datetime.now().strftime('%Y-%m-%d')

# Timestamped sub-folders for each run
DOWNLOAD_RUN_DIR = os.path.join(DOWNLOAD_DIR, RUN_TIMESTAMP)
OUTPUT_RUN_DIR   = os.path.join(OUTPUT_DIR, RUN_TIMESTAMP)

# Latest folder — always holds the most recent output
LATEST_OUTPUT_DIR = os.path.join(OUTPUT_DIR, 'latest')

# ── Source ────────────────────────────────────────────────────────────────────
BASE_URL = (
    'https://www.bankofengland.co.uk/markets/'
    'bank-of-england-market-operations-guide/results-and-usage-data'
)

# ── Browser ───────────────────────────────────────────────────────────────────
HEADLESS_MODE      = True          # always True — Docker has no display
WAIT_TIMEOUT       = 60
PAGE_LOAD_DELAY    = 5
DOWNLOAD_WAIT_TIME = 120

# ── Download targets ─────────────────────────────────────────────────────────
# Search text used to dynamically locate download links on the page
DOWNLOAD_TARGETS = [
    {
        'search_text': 'Gilt purchase operational results',
        'original_name': 'gilt-purchase-operational-results.xlsx',
        'output_name': f'gilt-purchase-operational-results_{DATE_SUFFIX}.xlsx',
    },
    {
        'search_text': 'Gilt sales operational results',
        'original_name': 'gilt-sales-time-series.xlsx',
        'output_name': f'gilt-sales-time-series_{DATE_SUFFIX}.xlsx',
    },
]

# ── Cookie selector ──────────────────────────────────────────────────────────
COOKIE_ACCEPT_SELECTOR = 'button.cookie__button[data-cookie="analytics"]'

# ── Download settings ────────────────────────────────────────────────────────
MAX_DOWNLOAD_RETRIES = 3
RETRY_DELAY          = 3.0
