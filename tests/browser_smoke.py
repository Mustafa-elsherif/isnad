"""Exercise the public build on desktop and mobile, without external services."""

import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


def exercise(page, width):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(12000)
    page.goto(f"http://127.0.0.1:{http.server_port}/", wait_until="networkidle")
    assert "الصباح" in page.inner_text("mark")
    page.click("summary")
    page.fill("#source", "🌿. افتتحت المكتبة في يناير. <b>abc</b>")
    page.fill("#q", "المكتبة")
    page.click("#go")
    assert page.inner_text("mark") == "افتتحت المكتبة في يناير."
    assert page.locator("#context b").count() == 0
    page.fill("#q", "البحار")
    page.click("#go")
    assert page.is_hidden("#answer")
    page.fill("#source", "")
    page.click("summary")
    page.locator("#examples button").first.click()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert not errors, errors
    if os.getenv("CAPTURE") and width == 1280:
        page.screenshot(path="docs/images/live.png", full_page=True)


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory="_site")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    executable_path=os.getenv("CHROME_BIN") or shutil.which("google-chrome")
                )
                for size in [(390, 844), (1280, 900)]:
                    tab = browser.new_page(
                        viewport=dict(zip(("width", "height"), size, strict=True))
                    )
                    exercise(tab, size[0])
                    print("Passed", size)
                    tab.close()
                browser.close()
        finally:
            http.shutdown()
