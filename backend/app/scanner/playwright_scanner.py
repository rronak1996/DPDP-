"""Playwright headless browser scanner implementation."""
import asyncio
import platform
import concurrent.futures
from typing import Optional, List
from urllib.parse import urlparse, urljoin
from playwright.async_api import async_playwright, Browser, TimeoutError as PlaywrightTimeoutError

from app.core.config import settings
from app.core.logging import logger
from app.scanner.models import PageSnapshot
from app.scanner.extractor import extract_page_snapshot
from app.scanner.exceptions import (
    ScanTimeoutError,
    WebsiteUnavailableError,
    ScanBlockedError,
    InvalidUrlError,
)

# Thread pool for running Playwright on Windows where the default event loop
# inside uvicorn does not support subprocess creation.
_executor = concurrent.futures.ThreadPoolExecutor(max_workers=3, thread_name_prefix="pw-scan")


class PlaywrightScanner:
    """Renders websites in a sandboxed headless browser and extracts structured page data."""

    def __init__(self, timeout_seconds: Optional[int] = None):
        self.timeout_ms = (timeout_seconds or settings.SCAN_TIMEOUT_SECONDS) * 1000

    async def scan_url(self, url: str) -> PageSnapshot:
        """Public entry point. Delegates to a thread-safe wrapper on Windows."""
        parsed = urlparse(url)
        if not parsed.scheme or parsed.scheme.lower() not in ("http", "https"):
            raise InvalidUrlError("URL scheme must be http or https")

        if platform.system() == "Windows":
            # Run Playwright in a dedicated thread with its own ProactorEventLoop
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(_executor, self._scan_in_thread, url)
        else:
            return await self._scan_impl(url)

    def _scan_in_thread(self, url: str) -> PageSnapshot:
        """Creates a new ProactorEventLoop in the current thread and runs the scan."""
        loop = asyncio.new_event_loop()
        if platform.system() == "Windows":
            loop = asyncio.ProactorEventLoop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self._scan_impl(url))
        finally:
            loop.close()

    async def _scan_impl(self, url: str) -> PageSnapshot:
        """Core scanning logic: navigates, extracts DOM, follows privacy policy links."""
        logger.info(f"[SCAN] navigating to: {url}")

        async with async_playwright() as p:
            browser: Optional[Browser] = None
            try:
                browser = await p.chromium.launch(
                    headless=settings.PLAYWRIGHT_HEADLESS,
                    args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled"],
                )
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
                    viewport={"width": 1280, "height": 800},
                    locale="en-US",
                    ignore_https_errors=True,
                )
                page = await context.new_page()
                page.set_default_timeout(self.timeout_ms)

                response = None
                try:
                    response = await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                except PlaywrightTimeoutError:
                    raise ScanTimeoutError(f"Navigation to {url} timed out after {self.timeout_ms // 1000}s.")
                except Exception as e:
                    err_msg = str(e)
                    if any(term in err_msg for term in ["ERR_NAME_NOT_RESOLVED", "ERR_CONNECTION_REFUSED", "ERR_CONNECTION_TIMED_OUT", "ERR_ADDRESS_UNREACHABLE", "ERR_CONNECTION_CLOSED"]):
                        raise WebsiteUnavailableError(f"Website is unavailable or could not be reached: {url}")
                    if "Timeout" in err_msg:
                        raise ScanTimeoutError(f"Navigation timed out: {url}")
                    raise WebsiteUnavailableError(f"Failed to connect to {url}: {err_msg}")

                if response is not None:
                    status_code = response.status
                    if status_code in (401, 403):
                        raise ScanBlockedError(f"Access to {url} was blocked by security controls (HTTP {status_code}).")
                    elif status_code == 404:
                        raise WebsiteUnavailableError(f"Target page was not found at {url} (HTTP 404).")
                    elif status_code >= 500:
                        raise WebsiteUnavailableError(f"Target server error on {url} (HTTP {status_code}).")

                # Allow page to settle for JavaScript-rendered forms
                try:
                    await page.wait_for_timeout(2000)
                except Exception:
                    pass

                title = await page.title()
                html_content = await page.content()

                # Guard against anti-bot challenge / Cloudflare interstitial pages served with HTTP 200
                lower_html = html_content.lower()
                lower_title = title.lower()
                bot_challenge_detected = (
                    ("attention required! | cloudflare" in lower_title)
                    or ("just a moment..." in lower_title and "cloudflare" in lower_html)
                    or ("cf-turnstile" in lower_html and "challenge" in lower_html)
                    or ("rayid:" in lower_html and "designing again soon" in lower_html)
                    or ("checking your browser before accessing" in lower_html)
                )
                if bot_challenge_detected:
                    raise ScanBlockedError(f"Access to {url} was blocked by automated bot security controls (Cloudflare/Challenge page).")

                logger.info(f"[SCAN] page loaded (title='{title}', length={len(html_content)} bytes)")
                snapshot = extract_page_snapshot(url=url, html_content=html_content, title=title)

                # Follow privacy policy / terms links within safe bounds (max 2 links, 10s timeout)
                privacy_links = [
                    l for l in snapshot.links
                    if l.is_privacy_related and l.href and not l.href.startswith("javascript:") and not l.href.startswith("#")
                ]

                seen_policy_urls = set()
                for link in privacy_links[:2]:
                    full_policy_url = urljoin(url, link.href)
                    pol_parsed = urlparse(full_policy_url)
                    if pol_parsed.scheme.lower() not in ("http", "https"):
                        continue
                    if full_policy_url in seen_policy_urls or full_policy_url == url:
                        continue
                    seen_policy_urls.add(full_policy_url)

                    try:
                        logger.info(f"[SCAN] following linked privacy policy: {full_policy_url}")
                        pol_page = await context.new_page()
                        pol_page.set_default_timeout(10000)
                        pol_res = await pol_page.goto(full_policy_url, wait_until="domcontentloaded", timeout=10000)
                        if pol_res and pol_res.status < 400:
                            await pol_page.wait_for_timeout(500)
                            pol_html = await pol_page.content()
                            pol_title = await pol_page.title()
                            pol_snapshot = extract_page_snapshot(url=full_policy_url, html_content=pol_html, title=pol_title)
                            
                            snapshot.linked_privacy_texts.append(pol_snapshot.visible_text)
                            snapshot.page_text_snippets.extend(pol_snapshot.page_text_snippets)
                            logger.info(f"[SCAN] linked privacy policy retrieved ({len(pol_html)} bytes, {len(pol_snapshot.page_text_snippets)} snippets)")
                        await pol_page.close()
                    except Exception as pol_err:
                        logger.warning(f"Could not load linked privacy policy at {full_policy_url}: {pol_err}")

                return snapshot

            finally:
                if browser:
                    await browser.close()
                    logger.info("Playwright browser closed cleanly.")

    @staticmethod
    def scan_html(url: str, html_content: str, title: str = "") -> PageSnapshot:
        """Synchronously parses an HTML string into a PageSnapshot without launching a browser (useful for testing)."""
        return extract_page_snapshot(url=url, html_content=html_content, title=title)

