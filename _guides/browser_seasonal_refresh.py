"""Fresh, independently renewed and expired seasonal journeys; no external request or POST."""
from datetime import datetime
from pathlib import Path
import shutil
import sys
from zoneinfo import ZoneInfo
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest

SITE = site_manifest()
WINTER = SITE["winter_release"]["routes"]
APRIL = SITE["travel_release"]["routes"]["antibes-month-4"]
WEEK = SITE["stay_itineraries"]["plans"][-1]["locales"]


def check(browser, origin, width, lang, label):
    clock = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat() if label == "actual" else (
        {"historical": "2026-12-18", "holiday": "2027-01-01", "stale": "2027-01-13"}[label])
    mimosa_live = "2026-12-16" <= clock <= "2027-01-05"
    nice_live = "2026-12-16" <= clock <= "2026-12-29"
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        nice, mimosa = WINTER["nice-carnival"][lang], WINTER["mandelieu-mimosa-festival"][lang]
        assert page.goto(origin + "/about.html").status == 200
        guide_link(page, nice).press("Enter")
        page.wait_for_url(origin + nice)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + nice)
        assert (page.locator('main time[datetime="2027-02-09"]').count() > 0) == nice_live
        assert (page.locator('main time[datetime="2027-02-10"]').count() > 0) == mimosa_live
        page.locator(f'main a[href="{mimosa}"]').first.press("Enter")
        page.wait_for_url(origin + mimosa)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + mimosa)
        for loc, path in WINTER["mandelieu-mimosa-festival"].items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href", ORIGIN + path)
        assert (page.locator('main time[datetime="2027-02-10"]').count() > 0) == mimosa_live
        expect(page.locator("main .winter-ticket-choice a")).to_have_count(2)
        expect(page.locator('main .winter-ticket-choice a[href="https://boutique.mandelieu-tourisme.com/fete-mimosa.html"]')).to_have_count(1)
        expect(page.locator('main a[href*="horaires/mandelieu-la-napoule/antibes"]')).to_have_count(1)
        expect(page.locator('main a[href*="horaires/antibes/mandelieu-la-napoule"]')).to_have_count(0)
        assert page.locator("main .winter-ticket-choice").evaluate("el => el.scrollWidth <= el.clientWidth")
        week = WEEK[lang]["route"]
        page.locator(f'main a[href="{week}"]').press("Enter")
        page.wait_for_url(origin + week)
        expect(page.locator("main .stay-day")).to_have_count(7)
        page.go_back()
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)
        page.goto(origin + "/about.html")
        guide_link(page, APRIL[lang]).press("Enter")
        page.wait_for_url(origin + APRIL[lang])
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + APRIL[lang])
        expect(page.locator('main a[href*="jardin-thuret.hub.inrae.fr"]')).to_have_count(1)
        page.locator(f'main a[href="{week}"]').press("Enter")
        page.wait_for_url(origin + week)
        expect(page.locator("main .stay-day")).to_have_count(7)
        page.go_back()
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            label = Path(directory).name
            with serve(Path(directory)) as origin:
                for width in (320, 390, 1280):
                    for lang in ("fr", "en"):
                        check(browser, origin, width, lang, label)
                        print(f"{label}: {lang} {width}px passed")
        browser.close()
