"""Verify airport rail disruption on local rendered pages without external requests."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from build import ORIGIN
from test_rail_disruption import ROUTES


def check(browser, origin, width, lang, js, active):
    route = "/" + next(p for p in ROUTES if p.startswith("fr/") == (lang == "fr"))
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=js, service_workers="block") as context:
        context.route("**/*", lambda r: r.continue_() if r.request.method == "GET"
                      and r.request.url.startswith(origin + "/") else r.abort())
        page = context.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin + route).status == 200
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + route)
        main = page.locator("main")
        expect(main).to_contain_text(("21 au 24 janvier 2027" if lang == "fr" else "21–24 January 2027")
                                    if active else ("Consultez le calendrier actuel" if lang == "fr"
                                                    else "Check the current SNCF works calendar"))
        expect(main.locator('a[href*="les-arcs-vintimille-nice-tende-janvier"]')).to_have_count(1)
        assert main.evaluate("el => el.scrollWidth <= el.clientWidth")
        main.locator(".enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory = Path(raw)
            with serve(directory) as origin:
                for width in (320, 390, 1280):
                    for lang in ("fr", "en"):
                        for js in (False, True):
                            check(browser, origin, width, lang, js, directory.name == "active")
                            print(directory.name, width, lang, js, "PASS")
        browser.close()
