"""Native comparison choices, date-rechecked sources and existing inquiry path."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest

SITE = site_manifest()
ROUTES = SITE["travel_release"]["routes"]
OWNERS = ("antibes-vs-nice", "antibes-vs-cannes")
WEEK = SITE["stay_itineraries"]["plans"][-1]["locales"]


def check(browser, origin, width, lang):
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        for owner in OWNERS:
            route = ROUTES[owner][lang]
            assert page.goto(origin + "/about.html").status == 200
            guide_link(page, route).press("Enter")
            page.wait_for_url(origin + route)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + route)
            for locale, target in ROUTES[owner].items():
                expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href", ORIGIN + target)
            expect(page.locator("main .stay-comparison")).to_have_count(1)
            table = page.locator("main table.travel-choices")
            expect(table.locator('th[scope="row"]')).to_have_count(3)
            assert table.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
            expect(table.locator('a[href*="zou-cote-d-azur"]')).to_have_count(1)
            week = WEEK[lang]["route"]
            page.locator(f'main a[href="{week}"]').press("Enter")
            page.wait_for_url(origin + week)
            expect(page.locator("main .stay-day")).to_have_count(7)
            page.go_back()
            peer = ROUTES[OWNERS[1] if owner == OWNERS[0] else OWNERS[0]][lang]
            page.locator(f'main a[href="{peer}"]').press("Enter")
            page.wait_for_url(origin + peer)
            expect(page.locator("main .stay-comparison")).to_have_count(1)
            page.go_back()
            page.locator("main .enquiry-cta a").press("Enter")
            page.wait_for_url(origin + "/contact.html"+("?lang=fr" if lang == "fr" else "")+"#enquiry")
            expect(page.locator("#enquiry")).to_have_count(1)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320, 390, 1280):
                    for lang in ("fr", "en"):
                        check(browser, origin, width, lang)
                        print(f"{Path(directory).name}: {lang} {width}px, two comparisons passed")
        browser.close()
