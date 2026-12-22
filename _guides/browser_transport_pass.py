"""No-JavaScript discovery and inquiry journeys at fresh and expired clocks."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN

ROUTES={
 "en":"/guides/french-riviera-transport-pass.html",
 "fr":"/fr/guides/pass-transports-cote-azur.html",
}
SOURCES={
 "en":["/guides/antibes-without-car.html","/guides/french-riviera-without-car-ter.html","/guides/nice-airport-to-antibes-by-train.html"],
 "fr":["/fr/guides/antibes-sans-voiture.html","/fr/guides/cote-azur-sans-voiture-ter.html","/fr/guides/aeroport-nice-antibes-en-train.html"],
}
def check(browser,origin,width,lang,fresh):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        dest=ROUTES[lang]
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,dest).press("Enter")
        page.wait_for_url(origin+dest)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
        for locale,target in ROUTES.items():
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+target)
        expect(page.locator('main a[href*="pass-sudazur-explore"]')).to_have_count(3)
        expect(page.locator('main a[href*="acces/transports-en-commun"]')).to_have_count(1)
        assert ("Vautrin" in page.locator("main").inner_text())==fresh
        assert ("Menton-Garavan" in page.locator("main").inner_text())==fresh
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        for source in SOURCES[lang]:
            assert page.goto(origin+source).status==200
            page.locator(f'main a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin+dest)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        check(browser,origin,width,lang,Path(directory).name=="holiday")
                        print(f"{Path(directory).name}: {lang} {width}px travel-pass decision passed")
        browser.close()
