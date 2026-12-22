"""Existing coast / transport choices and enquiry journey, without JavaScript."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from travel_guides import RELATED

def check(browser, origin, width, lang):
    routes = site_manifest()["travel_release"]["routes"]["cap-antibes-coastal-path"]
    coast, transport = routes[lang], RELATED["transport"][lang][0]
    with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=False,
                             is_mobile=width<500, has_touch=width<500, service_workers="block") as c:
        c.route("**/*", lambda route: route.continue_() if route.request.method=="GET"
                and route.request.url.startswith(origin+"/") else route.abort())
        p = c.new_page()
        p.set_default_timeout(5000)
        assert p.goto(origin+"/about.html").status == 200
        guide_link(p, coast).press("Enter")
        p.wait_for_url(origin + coast)
        expect(p.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + coast)
        assert p.locator("table.travel-choices").count() == 2
        for table in p.locator("table.travel-choices").all():
            expect(table).to_be_visible()
            expect(table.locator('th[scope="row"]')).to_have_count(3)
            assert table.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        assert p.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        other = "fr" if lang == "en" else "en"
        p.locator(f'main a[lang="{other}"]').press("Enter")
        p.wait_for_url(origin+routes[other])
        p.locator(f'main a[lang="{lang}"]').press("Enter")
        p.wait_for_url(origin+coast)
        p.locator(f'main a[href="{transport}"]').press("Enter")
        p.wait_for_url(origin+transport)
        expect(p.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + transport)
        table=p.locator("table.travel-choices")
        expect(table.locator('th[scope="row"]')).to_have_count(3)
        assert table.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        assert p.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        p.locator(f'main a[href="{coast}"]').press("Enter")
        p.wait_for_url(origin+coast)
        for key in ("local","beaches","itinerary"):
            dest = RELATED[key][lang][0]
            p.locator(f'main a[href="{dest}"]').first.press("Enter")
            p.wait_for_url(origin+dest)
            expect(p.locator("html")).to_have_attribute("lang",lang)
            p.go_back()
        p.locator("main .enquiry-cta a").press("Enter")
        p.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
        expect(p.locator("#direct")).to_be_visible()

if __name__ == "__main__":
    with sync_playwright() as play:
        b=play.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        check(b,origin,width,lang)
                        print(f"{Path(directory).name}: {lang} {width}px passed")
        b.close()
