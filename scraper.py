# scraper.py
# Downloads Gilt purchase and sales operational results from Bank of England
# using Selenium with stealth to mimic human interaction.

import os
import sys
import time
import glob
import shutil
import logging
import subprocess
import random

import config

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Chrome version detection (Windows dev + Linux Docker)
# ─────────────────────────────────────────────────────────────────────────────

def get_chrome_version():
    """Detect Chrome major version — works on Windows (dev) and Linux (Docker)."""
    if sys.platform == 'win32':
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'Software\Google\Chrome\BLBeacon',
            )
            return winreg.QueryValueEx(key, 'version')[0].split('.')[0]
        except Exception:
            pass
    for cmd in ['google-chrome', 'google-chrome-stable',
                'chromium', 'chromium-browser']:
        try:
            out = subprocess.check_output(
                [cmd, '--version'], stderr=subprocess.DEVNULL
            ).decode()
            return out.strip().split()[-1].split('.')[0]
        except Exception:
            continue
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Helper: wait utilities
# ─────────────────────────────────────────────────────────────────────────────

def _human_delay(lo=0.4, hi=1.2):
    """Small random pause to mimic human speed."""
    time.sleep(random.uniform(lo, hi))


def _wait_and_click(driver, by, value, timeout=None, description='element'):
    """Wait for an element to be clickable, scroll into view, then click."""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    timeout = timeout or config.WAIT_TIMEOUT
    wait = WebDriverWait(driver, timeout)
    el = wait.until(EC.element_to_be_clickable((by, value)))
    driver.execute_script('arguments[0].scrollIntoView({block:"center"});', el)
    _human_delay()
    el.click()
    logger.debug(f'Clicked: {description}')
    return el


def _wait_for(driver, by, value, timeout=None, description='element'):
    """Wait for element presence and return it."""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    timeout = timeout or config.WAIT_TIMEOUT
    wait = WebDriverWait(driver, timeout)
    el = wait.until(EC.presence_of_element_located((by, value)))
    logger.debug(f'Found: {description}')
    return el


# ─────────────────────────────────────────────────────────────────────────────
# Driver builder
# ─────────────────────────────────────────────────────────────────────────────

def _build_driver(download_dir):
    """Create a Selenium stealth Chrome driver."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    try:
        from selenium_stealth import stealth
    except ImportError:
        stealth = None

    abs_dl = os.path.abspath(download_dir)
    os.makedirs(abs_dl, exist_ok=True)

    opts = Options()
    if config.HEADLESS_MODE:
        opts.add_argument('--headless=new')
        opts.add_argument('--disable-gpu')

    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--window-size=1920,1080')
    opts.add_argument('--disable-blink-features=AutomationControlled')
    opts.add_argument(
        'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/131.0.0.0 Safari/537.36'
    )

    prefs = {
        'download.default_directory': abs_dl,
        'download.prompt_for_download': False,
        'download.directory_upgrade': True,
        'safebrowsing.enabled': False,
    }
    opts.add_experimental_option('prefs', prefs)
    opts.add_experimental_option('excludeSwitches', ['enable-automation'])
    opts.add_experimental_option('useAutomationExtension', False)

    driver = webdriver.Chrome(options=opts)
    driver.set_page_load_timeout(config.WAIT_TIMEOUT * 2)

    # Apply selenium-stealth if available
    if stealth is not None:
        stealth(
            driver,
            languages=['en-US', 'en'],
            vendor='Google Inc.',
            platform='Win32',
            webgl_vendor='Intel Inc.',
            renderer='Intel Iris OpenGL Engine',
            fix_hairline=True,
        )
        logger.info('Selenium stealth applied')

    # Suppress navigator.webdriver flag
    driver.execute_cdp_cmd(
        'Page.addScriptToEvaluateOnNewDocument',
        {'source': 'Object.defineProperty(navigator,"webdriver",'
                    '{get:()=>undefined})'},
    )

    logger.info(f'Chrome driver ready — download dir: {abs_dl}')
    return driver


# ─────────────────────────────────────────────────────────────────────────────
# Step helpers
# ─────────────────────────────────────────────────────────────────────────────

def _handle_cookies(driver):
    """Accept cookies if the consent bar appears."""
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import TimeoutException

    logger.info('Handling cookie consent...')
    try:
        _wait_and_click(
            driver, By.CSS_SELECTOR,
            config.COOKIE_ACCEPT_SELECTOR,
            timeout=10,
            description='Accept recommended cookies',
        )
        _human_delay(1.0, 2.0)
        logger.info('Cookie consent accepted')
    except TimeoutException:
        logger.info('No cookie consent bar — continuing')
    except Exception as e:
        logger.warning(f'Cookie handling error (non-fatal): {e}')


def _find_and_click_download_link(driver, search_text):
    """
    Dynamically search the page for a link containing the given text
    and click it to trigger a download.
    """
    from selenium.webdriver.common.by import By

    logger.info(f'Searching for download link: "{search_text}"')

    # Find all <a> tags that contain the search text
    links = driver.find_elements(By.TAG_NAME, 'a')
    for link in links:
        try:
            link_text = link.text.strip()
            if search_text.lower() in link_text.lower():
                href = link.get_attribute('href')
                if href and '.xlsx' in href.lower():
                    logger.info(f'Found download link: {link_text} -> {href}')
                    driver.execute_script(
                        'arguments[0].scrollIntoView({block:"center"});', link
                    )
                    _human_delay()
                    link.click()
                    logger.info(f'Clicked download link for: {search_text}')
                    return True
        except Exception:
            continue

    # Fallback: search by partial link text using list-links structure
    list_items = driver.find_elements(
        By.CSS_SELECTOR, 'li.list-links__item a.list-links__link'
    )
    for link in list_items:
        try:
            link_text = link.text.strip()
            if search_text.lower() in link_text.lower():
                href = link.get_attribute('href')
                logger.info(f'Found download link (fallback): {link_text} -> {href}')
                driver.execute_script(
                    'arguments[0].scrollIntoView({block:"center"});', link
                )
                _human_delay()
                link.click()
                logger.info(f'Clicked download link for: {search_text}')
                return True
        except Exception:
            continue

    raise RuntimeError(f'Download link not found for: "{search_text}"')


def _wait_for_downloaded_file(download_dir, expected_count, timeout=None):
    """
    Poll the download directory until the expected number of .xlsx files appear
    (and no .crdownload / .tmp partial files remain).
    Returns the list of downloaded file paths.
    """
    timeout = timeout or config.DOWNLOAD_WAIT_TIME
    abs_dir = os.path.abspath(download_dir)
    logger.info(
        f'Waiting for {expected_count} file(s) in: {abs_dir} '
        f'(timeout={timeout}s)'
    )

    start = time.time()
    while time.time() - start < timeout:
        partials = (
            glob.glob(os.path.join(abs_dir, '*.crdownload'))
            + glob.glob(os.path.join(abs_dir, '*.tmp'))
        )
        xlsx_files = glob.glob(os.path.join(abs_dir, '*.xlsx'))

        if len(xlsx_files) >= expected_count and not partials:
            xlsx_files.sort(key=os.path.getmtime, reverse=True)
            for f in xlsx_files:
                size = os.path.getsize(f)
                logger.info(
                    f'Download complete: {os.path.basename(f)} ({size:,} bytes)'
                )
            return xlsx_files

        time.sleep(2)

    raise RuntimeError(
        f'Download timed out after {timeout}s — '
        f'expected {expected_count} .xlsx file(s) in {abs_dir}'
    )


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def download():
    """
    Full Bank of England scraping workflow.
    Returns a list of downloaded file paths.
    """
    download_dir = config.DOWNLOAD_RUN_DIR
    os.makedirs(download_dir, exist_ok=True)

    driver = None
    try:
        driver = _build_driver(download_dir)

        # Navigate
        logger.info(f'Navigating to: {config.BASE_URL}')
        driver.get(config.BASE_URL)
        time.sleep(config.PAGE_LOAD_DELAY)
        logger.info('Page loaded')

        # Cookies
        _handle_cookies(driver)

        # Wait for dynamic content to load
        _human_delay(2.0, 3.0)

        # Click each download link
        for target in config.DOWNLOAD_TARGETS:
            _find_and_click_download_link(driver, target['search_text'])
            _human_delay(2.0, 3.0)

        # Wait for all files to download
        downloaded_files = _wait_for_downloaded_file(
            download_dir, len(config.DOWNLOAD_TARGETS)
        )

        return downloaded_files

    finally:
        if driver:
            driver.quit()
            logger.info('Browser closed')
