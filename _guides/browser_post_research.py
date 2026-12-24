"""Follow all contextual decision links and the existing no-submit inquiry."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest

SITE = site_manifest()
WEEK = SITE["stay_itineraries"]["plans"][-1]["locales"]
ROUTES = {
    "riviera-ter-day-trips": {"en": "/guides/french-riviera-without-car-ter.html", "fr": "/fr/guides/cote-azur-sans-voiture-ter.html"},
    "antibes-month-2": SITE["travel_release"]["routes"]["antibes-month-2"],
    "antibes-month-4": SITE["travel_release"]["routes"]["antibes-month-4"],
    "antibes-with-toddlers": SITE["travel_release"]["routes"]["antibes-with-toddlers"],
    "riviera-family-nature-science": SITE["travel_release"]["routes"]["riviera-family-nature-science"],
    "four-day-family-car-free-stay": {lang: page["route"] for lang, page in next(p for p in SITE["stay_itineraries"]["plans"] if p["id"] == "four-day-family-car-free-stay")["locales"].items()},
    "nice-carnival": SITE["winter_release"]["routes"]["nice-carnival"],
    "menton-lemon-festival": SITE["winter_release"]["routes"]["menton-lemon-festival"],
    "mandelieu-mimosa-festival": SITE["winter_release"]["routes"]["mandelieu-mimosa-festival"],
    "seven-day-antibes-coast-markets-stay": {lang: page["route"] for lang, page in WEEK.items()},
}


def check(browser, origin, width, lang):
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        for link in SITE["post_research_links"]["links"]:
            source, target = ROUTES[link["source"]][lang], ROUTES[link["target"]][lang]
            assert page.goto(origin + "/about.html").status == 200
            guide_link(page, source).press("Enter")
            page.wait_for_url(origin + source)
            block = page.locator("main .post-research-link").filter(has=page.locator(f'a[href="{target}"]'))
            expect(block).to_have_count(1)
            assert block.evaluate("el => el.scrollWidth <= el.clientWidth")
            block.locator(f'a[href="{target}"]').press("Enter")
            page.wait_for_url(origin + target)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + target)
            expect(page.locator("html")).to_have_attribute("lang", lang)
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
                        print(f"{Path(directory).name}: {lang} {width}px, contextual journeys passed")
        browser.close()
