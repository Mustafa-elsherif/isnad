"""The page in a real browser, on a phone, a tablet and a desk. It needs only the folder ``web``."""

import os
import re
import sys
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

WEB = Path(__file__).resolve().parent.parent / "web"
SIZES = {"phone": (390, 844), "tablet": (820, 1100), "desk": (1360, 900)}
expect.set_options(timeout=60_000)


class Quiet(SimpleHTTPRequestHandler):
    extensions_map = SimpleHTTPRequestHandler.extensions_map | {".mjs": "text/javascript"}

    def log_message(self, *_):
        pass


@contextmanager
def serving():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=WEB))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()


def answered(page, after=0):
    """Wait until more than ``after`` answers have been shown."""
    folio = page.locator("#folio")
    expect(folio).to_have_attribute("data-answers", re.compile(r"\d+"))
    expect(folio).not_to_have_attribute(
        "data-answers", re.compile(f"^({'|'.join(map(str, range(after + 1)))})$")
    )
    expect(folio).to_have_attribute("aria-busy", "false")


def shown(page):
    return int(page.locator("#folio").get_attribute("data-answers") or 0)


def ask(page, question):
    before = shown(page)
    page.fill("#question", question)
    page.press("#question", "Enter")
    answered(page, before)


def squeezed(text):
    return " ".join(text.split())


def walk(page, base):
    """Everything someone does here, in one visit."""
    page.goto(base + "#q=" + "من بنى الجامع الأزهر؟")
    answered(page)
    quote = page.inner_text("#quote")
    assert "جوهر" in quote + page.inner_text("#notes"), quote
    # The quote stands, letter for letter, in the page that is shown around it.
    assert squeezed(page.inner_text("#page mark")).replace(" ⁘ ", " ") == squeezed(quote)
    assert "ج " in page.inner_text("#chain .where")

    # A word in the margin comes to the middle.
    page.locator(".note").first.click()
    expect(page.locator("#quote")).not_to_have_text(quote)

    # The whole printed page, and the next one.
    ask(page, "ما عيد الشهيد بمصر؟")
    if page.is_visible("#whole"):
        page.click("#whole")
        expect(page.locator("#whole")).to_be_hidden()
        assert "…" not in page.inner_text("#page")[-2:]
    here = page.inner_text("#page")
    page.click("#after")
    expect(page.locator("#page")).not_to_have_text(here)

    # One book alone.
    for title in ("المواعظ", "حسن"):
        before = shown(page)
        page.locator(".book", has_text=title).click()
        answered(page, before)
    ask(page, "ما القلقاس؟")
    assert "البغدادي" in page.inner_text("#chain")
    page.reload()
    answered(page)

    # The index has found its own page numbers.
    expect(page.locator("#index span", has_text="…")).to_have_count(0)
    before = shown(page)
    page.locator("#index button", has_text="القلقاس").click()
    answered(page, before)
    assert page.input_value("#question") == "ما القلقاس؟"

    # Someone's own text, which is text and nothing else.
    page.click("#mine summary")
    page.fill("#text", "افتتحت المكتبة في يناير. <b>abc</b> وأغلقت في مارس.")
    page.click("#use")
    expect(page.locator("#state")).to_contain_text("نصك وحده")
    ask(page, "متى افتتحت المكتبة؟")
    assert page.inner_text("#quote") == "افتتحت المكتبة في يناير."
    assert page.locator("#page b").count() == 0
    page.fill("#text", "")
    page.click("#use")
    expect(page.locator("#state")).to_contain_text("عادت الكتب")
    ask(page, "xylophone qwerty")
    expect(page.locator("#verdict")).to_contain_text("ليس في الكتب")
    ask(page, "من بنى باب زويلة وأين يقع؟")
    assert page.locator("#tabs button").count() == 2


def main():
    only = sys.argv[1:] or list(SIZES)
    with serving() as base, sync_playwright() as play:
        browser = play.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
        for name in only:
            width, height = SIZES[name]
            page = browser.new_page(viewport={"width": width, "height": height})
            troubles = []
            page.on("pageerror", lambda e, t=troubles: t.append(str(e)))
            page.on(
                "console", lambda m, t=troubles: m.type in ("error", "warning") and t.append(m.text)
            )
            page.on("requestfailed", lambda r, t=troubles: t.append(r.url))
            page.on(
                "request",
                lambda r, t=troubles: r.url.startswith((base, "blob:", "data:")) or t.append(r.url),
            )
            walk(page, base)
            assert page.evaluate("() => document.documentElement.scrollWidth") <= width
            assert not troubles, troubles
            page.close()
            print(name, "passed")
        browser.close()


if __name__ == "__main__":
    main()
