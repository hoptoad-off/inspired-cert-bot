"""HTML certificate -> PDF/PNG through headless Chromium (one shared browser)."""
import asyncio
from pathlib import Path

from playwright.async_api import Browser, async_playwright

TEMPLATE = (Path(__file__).parent / "assets" / "certificate.html").resolve().as_uri()
ROLE_KEY = {"attendee": "att", "speaker": "spk", "volunteer": "vol"}
# 297x210mm at 96dpi is 1123x794 css px; scale 2.5 gives ~2800px wide PNG
VIEWPORT = {"width": 1123, "height": 794}

_pw = None
_browser: Browser | None = None
_lock = asyncio.Lock()


async def _get_browser() -> Browser:
    global _browser, _pw
    async with _lock:
        if _browser is None or not _browser.is_connected():
            if _pw is None:
                _pw = await async_playwright().start()
            _browser = await _pw.chromium.launch(args=["--no-sandbox"])
    return _browser


async def render(role: str, name: str, session: str | None = None) -> tuple[bytes, bytes]:
    """Return (pdf, png) of one certificate."""
    browser = await _get_browser()
    page = await browser.new_page(viewport=VIEWPORT, device_scale_factor=2.5)
    try:
        await page.goto(TEMPLATE)
        await page.evaluate("d => window.renderCert(d)", {"role": ROLE_KEY[role], "name": name, "sess": session})
        pdf = await page.pdf(width="297mm", height="210mm", print_background=True, prefer_css_page_size=True)
        png = await page.locator("#cert").screenshot(type="png")
        return pdf, png
    finally:
        await page.close()


async def close() -> None:
    global _browser, _pw
    if _browser is not None:
        await _browser.close()
        _browser = None
    if _pw is not None:
        await _pw.stop()
        _pw = None


async def render_story(role: str, name: str, session: str | None = None) -> bytes:
    """Instagram story (1080x1920 PNG) with the certificate as a card."""
    browser = await _get_browser()
    page = await browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
    try:
        await page.goto(TEMPLATE)
        await page.evaluate("d => window.renderStory(d)", {"role": ROLE_KEY[role], "name": name, "sess": session})
        return await page.locator("#cert .story").screenshot(type="png")
    finally:
        await page.close()
