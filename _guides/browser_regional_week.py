"""No-script regional week alternatives and unchanged planning/inquiry journeys."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_itineraries import SUPPORT

SITE = site_manifest()
PLAN = SITE["stay_itineraries"]["plans"][-1]
ROUTES = SITE["travel_release"]["routes"]


def check(browser, origin, width, lang):
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        target = PLAN["locales"][lang]["route"]
        assert page.goto(origin + "/about.html").status == 200
        guide_link(page, target).press("Enter")
        page.wait_for_url(origin + target)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + target)
        for loc, entry in PLAN["locales"].items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href", ORIGIN + entry["route"])
        days = page.locator("main .stay-day")
        expect(days).to_have_count(7)
        expect(page.locator("main .stay-swaps")).to_have_count(2)
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        for idx, owner in ((2, "cannes-suquet-vieux-port"), (2, "lerins"), (5, "cap-antibes-coastal-path")):
            dest = ROUTES[owner][lang]
            days.nth(idx).locator(f'.stay-swaps a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin + dest)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            page.go_back()
        rail = page.locator("main .stay-regional a")
        rail.press("Enter")
        expect(page.locator("html")).to_have_attribute("lang", lang)
        page.go_back()
        for planner, _ in SUPPORT[lang]:
            page.locator(f'main .stay-tools a[href="{planner}"]').press("Enter")
            page.wait_for_url(origin + planner)
            page.go_back()
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320, 390, 1280):
                    for lang in ("fr", "en"):
                        check(browser, origin, width, lang)
                        print(f"{Path(directory).name}: {lang} {width}px passed")
        browser.close()
