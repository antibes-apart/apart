"""Smoke rendered Pages locally. Never submit the booking form."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import threading
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

ROUTES = [
    ("guides/cannes-film-festival-from-antibes.html", "fr/guides/festival-cannes-depuis-antibes.html", "2027-05-11"),
    ("guides/nice-carnival.html", "fr/guides/carnaval-nice-depuis-antibes.html", "2027-02-09"),
    ("guides/menton-lemon-festival.html", "fr/guides/fete-citron-menton-depuis-antibes.html", "2027-02-13"),
    ("guides/mandelieu-mimosa-festival.html", "fr/guides/fete-mimosa-mandelieu.html", "2027-02-10"),
    ("guides/canneseries-screening-from-antibes.html", "fr/guides/canneseries-projection-depuis-antibes.html", "2027-02-12"),
    ("guides/cannes-games-festival-from-antibes.html", "fr/guides/festival-des-jeux-cannes-depuis-antibes.html", "2027-02-26"),
    ("guides/mipim-cannes-from-antibes.html", "fr/guides/mipim-cannes-depuis-antibes.html", "2027-03-16"),
]

def main(fresh, stale):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for directory, active in ((fresh, True), (stale, False)):
            handler = functools.partial(SimpleHTTPRequestHandler, directory=str(Path(directory).resolve()))
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                for width, height in ((1440, 900), (375, 812)):
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.clock.install(time=datetime(2027, 1, 2, 12, tzinfo=timezone.utc))
                    posts = []
                    page.on("request", lambda request: posts.append(request.url) if request.method == "POST" else None)
                    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
                    for en, fr, date in ROUTES:
                        for path, alternate in ((en, "fr"), (fr, "en")):
                            response = page.goto(base + "/" + path, wait_until="domcontentloaded")
                            assert response and response.ok, path
                            assert page.locator("h1").count() == 1, path
                            assert page.locator('link[rel="canonical"]').count() == 1, path
                            assert page.locator(f'link[hreflang="{alternate}"]').count() == 1, path
                            assert (page.locator(f'time[datetime="{date}"]').count() > 0) == active, (path, active)
                            assert page.locator('a[href*="contact.html"]').count() > 0, path
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path
                            if en == "guides/nice-carnival.html":
                                assert (page.locator(".winter-stay-choices").count() > 0) == active, path
                            if en in ("guides/menton-lemon-festival.html", "guides/mandelieu-mimosa-festival.html"):
                                assert page.locator(".festival-visit-decision").count() == 1, path
                                assert (page.locator(".festival-visit-decision small").count() > 0) == active, path
                            links = page.locator("a[data-event-enquiry]")
                            has_suggestion = active and date in ("2027-05-11", "2027-02-12", "2027-02-26", "2027-03-16")
                            assert links.count() == int(has_suggestion), (path, active)
                            if has_suggestion:
                                query = parse_qs(urlparse(links.get_attribute("href")).query)
                                links.click()
                                page.locator('input[name="arrival"]').wait_for()
                                assert page.locator('input[name="arrival"]').input_value() == query["arrival"][0]
                                assert page.locator('input[name="departure"]').input_value() == query["departure"][0]
                                assert page.locator("#suggested-event-dates").count() == 1
                    page.goto(base + "/contact.html?arrival=2027-02-30&departure=2027-03-05#enquiry")
                    page.locator('input[name="arrival"]').wait_for()
                    assert page.locator('input[name="arrival"]').input_value() == ""
                    assert not posts, posts
                    page.close()
            finally:
                server.shutdown()
                server.server_close()
        browser.close()

if __name__ == "__main__":
    main(*sys.argv[1:3])
