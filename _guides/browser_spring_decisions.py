"""Follow spring regional decision links and the existing no-submit inquiry/planner."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_decisions import SUPPORT

SITE = site_manifest()
CFG = SITE["seasonal_stays"]
ROUTES = SITE["travel_release"]["routes"]


def check(browser, origin, width, lang):
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        source = SITE["annual_release"]["routes"]["grasse-expo-rose"][lang]
        target = CFG["page"]["locales"][lang]["route"]
        assert page.goto(origin + "/about.html").status == 200
        guide_link(page, source).press("Enter")
        page.wait_for_url(origin + source)
        page.locator("main .annual-planning a").press("Enter")
        page.wait_for_url(origin + target + "#spring")
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + target)
        for loc, entry in CFG["page"]["locales"].items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href", ORIGIN + entry["route"])
        region = page.locator("main .spring-regional-choices")
        expect(region.locator("li")).to_have_count(4)
        assert region.evaluate("el => el.scrollWidth <= el.clientWidth")
        for choice in CFG["seasons"]["spring"]["regional_choices"]:
            dest = ROUTES[choice["owner"]][lang]
            region.locator(f'a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin + dest)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            page.go_back()
        planner, _, inquiry, _ = SUPPORT[lang]
        page.locator(f'main .annual-stay a[href="{planner}"]').press("Enter")
        page.wait_for_url(origin + planner)
        page.go_back()
        page.locator(f'main .annual-stay a[href="{inquiry}"]').press("Enter")
        page.wait_for_url(origin + inquiry)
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
