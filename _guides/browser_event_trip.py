"""Read the date-scoped visitor decisions in both locales and follow the existing inquiry."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest

SITE = site_manifest()
ROUTES = SITE["annual_release"]["routes"]
OWNERS = {"jazz-a-juan": 2, "monte-carlo-masters": 3}


def check(browser, origin, width, lang):
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        for owner, count in OWNERS.items():
            route = ROUTES[owner][lang]
            assert page.goto(origin + "/about.html").status == 200
            guide_link(page, route).press("Enter")
            page.wait_for_url(origin + route)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + route)
            for locale, target in ROUTES[owner].items():
                expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href", ORIGIN + target)
            choices = page.locator("main .annual-visitor-decisions")
            expect(choices.locator("li")).to_have_count(count)
            expect(choices.locator("li a")).to_have_count(count)
            assert choices.evaluate("el => el.scrollWidth <= el.clientWidth")
            if owner == "jazz-a-juan":
                expect(choices.locator('a[href*="programmation-2027"]')).to_have_count(1)
                expect(page.locator('main time[datetime^="2027-07"]')).to_have_count(0)
            else:
                expect(choices.locator('a[href*="practical-information/travel-options"]')).to_have_count(1)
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
                        print(f"{Path(directory).name}: {lang} {width}px, two event trips passed")
        browser.close()
