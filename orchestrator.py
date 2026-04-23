# orchestrator.py
# Wires the full Bank of England pipeline: download → rename → save to output.

import os
import sys
import shutil
import logging

import config
from scraper import download

logger = logging.getLogger(__name__)


def _rename_and_save(downloaded_files):
    """
    Match downloaded files to their targets, rename with date suffix,
    and save to both timestamped and latest output folders.
    Returns dict with output file paths.
    """
    output_dir = config.OUTPUT_RUN_DIR
    latest_dir = config.LATEST_OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(latest_dir, exist_ok=True)

    saved_files = []

    for target in config.DOWNLOAD_TARGETS:
        original_name = target['original_name']
        output_name = target['output_name']

        # Find the matching downloaded file by original filename
        matched_file = None
        for dl_path in downloaded_files:
            if original_name.lower() in os.path.basename(dl_path).lower():
                matched_file = dl_path
                break

        if matched_file is None:
            # Fallback: match by partial name (first word before extension)
            search_key = original_name.split('.')[0].split('-')[0].lower()
            for dl_path in downloaded_files:
                if search_key in os.path.basename(dl_path).lower():
                    matched_file = dl_path
                    break

        if matched_file is None:
            logger.warning(f'No downloaded file matched: {original_name}')
            continue

        # Copy to timestamped output folder with date-suffixed name
        output_path = os.path.join(output_dir, output_name)
        shutil.copy2(matched_file, output_path)
        logger.info(f'Saved: {output_path}')

        # Copy to latest folder with date-suffixed name
        latest_path = os.path.join(latest_dir, output_name)
        shutil.copy2(matched_file, latest_path)
        logger.info(f'Latest: {latest_path}')

        saved_files.append({
            'source': matched_file,
            'output': output_path,
            'latest': latest_path,
        })

    return saved_files


def main():
    """Run the full pipeline. Returns 0 on success, 1 on failure."""
    logging.basicConfig(
        stream=sys.stdout,
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    # Silence noisy third-party loggers
    for noisy in ('selenium', 'selenium.webdriver', 'urllib3',
                   'urllib3.connectionpool'):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    try:
        logger.info('=== Bank_of_England pipeline started ===')
        logger.info(f'Timestamp: {config.RUN_TIMESTAMP}')
        logger.info(f'Source:    {config.BASE_URL}')
        logger.info(f'Targets:  {len(config.DOWNLOAD_TARGETS)} files')

        # ── Step 1: Download ─────────────────────────────────────────────
        logger.info('Step 1: Downloading files from Bank of England...')
        downloaded_files = download()
        logger.info(f'Downloaded {len(downloaded_files)} file(s)')

        # ── Step 2: Rename and save ──────────────────────────────────────
        logger.info('Step 2: Renaming and saving to output...')
        saved_files = _rename_and_save(downloaded_files)

        if not saved_files:
            logger.error('No files were saved — aborting')
            return 1

        # ── Summary ──────────────────────────────────────────────────────
        logger.info('=== Bank_of_England pipeline completed successfully ===')
        logger.info(f'Output dir:  {config.OUTPUT_RUN_DIR}')
        logger.info(f'Latest dir:  {config.LATEST_OUTPUT_DIR}')
        for f in saved_files:
            logger.info(f'  {os.path.basename(f["output"])}')

        return 0

    except Exception as e:
        logger.exception(f'Pipeline failed: {e}')
        return 1
