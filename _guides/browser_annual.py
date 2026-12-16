"""Run noindex annual event preview journeys without sending an enquiry."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    directory = Path(sys.argv[1]).resolve()
    data = json.loads((Path(__file__).parent / "annual-events.json").read_text())
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=directory))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://127.0.0.1:{server.server_port}"
    release = "--release" in sys.argv[2:]
    count = 0
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (320, 390, 1280):
                page = browser.new_page(viewport={"width": width, "height": 850})
                for event in data["events"]:
                    for locale, info in event["locales"].items():
                        page.goto(base + "/about.html", wait_until="domcontentloaded")
                        page.locator(f'a[href="{info["route"]}"]').click()
                        assert page.url == base + info["route"]
                        assert page.locator("html").get_attribute("lang") == locale
                        assert page.locator("main h1").inner_text() == info["title"]
                        if release:
                            assert page.locator('link[rel="canonical"]').get_attribute("href") == "https://www.apartantibes.com" + info["route"]
                            assert not page.locator('meta[name="robots"][content*="noindex"]').count()
                        else:
                            assert page.locator('meta[name="robots"]').get_attribute("content") == "noindex,follow"
                        assert page.locator(".contact-dock").is_visible()
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        assert "contact.html" in page.locator("main .enquiry-cta a").get_attribute("href")
                        count += 1
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join()
    print(f"{count} bilingual mobile/desktop journeys passed; no enquiry sent.")


if __name__ == "__main__":
    main()
