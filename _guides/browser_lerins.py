"""Check both local journey directions without JavaScript or external requests."""
from pathlib import Path
import shutil
import sys

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from travel_guides import RELATED


def check(browser, origin, width, lang, routes):
    with browser.new_context(viewport={"width": width, "height": 780}, java_script_enabled=False,
                             is_mobile=width < 500, has_touch=width < 500, service_workers="block") as context:
        context.route("**/*", lambda route: route.continue_() if route.request.method == "GET"
                      and route.request.url.startswith(origin + "/") else route.abort())
        page = context.new_page()
        page.set_default_timeout(5000)
        path = routes["lerins"][lang]
        page.goto(origin + "/about.html")
        guide_link(page, path).press("Enter")
        page.wait_for_url(origin + path)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + path)
        table = page.locator("table.travel-choices")
        expect(table).to_be_visible()
        expect(table.locator('th[scope="row"]')).to_have_count(2)
        expect(table.locator("a")).to_have_count(2)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert table.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        other = "fr" if lang == "en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin + routes["lerins"][other])
        page.locator(f'main a[lang="{lang}"]').press("Enter")
        page.wait_for_url(origin + path)
        for dest in (routes["cannes-suquet-vieux-port"][lang], RELATED["rail"][lang][0]):
            page.locator(f'main a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin + dest)
            page.locator(f'.trip-option a[href="{path}"]').press("Enter")
            page.wait_for_url(origin + path)
        for name in ("itinerary", "budget"):
            dest = RELATED[name][lang][0]
            page.locator(f'main a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin + dest)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            page.go_back()
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")
        expect(page.locator("#direct")).to_be_visible()
        expect(page.locator('#enquiry a[href^="mailto:"]').first).to_be_visible()


if __name__ == "__main__":
    routes = site_manifest()["travel_release"]["routes"]
    with sync_playwright() as play, serve(Path(sys.argv[1])) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (320, 390, 1280):
            for lang in ("fr", "en"):
                check(browser, origin, width, lang, routes)
                print(f"Passed {lang} {width}px without JavaScript")
        browser.close()
