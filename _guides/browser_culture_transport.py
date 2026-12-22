"""Native reciprocal transport and admissions links, before and after expiry."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from verify_culture_transport_export import PAIRS
from build import ORIGIN

def check(browser,origin,width,lang):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        target="/"+PAIRS["riviera-transport-pass"][lang]
        for owner in ("five-day-cultural-stay","nice-cimiez-museums"):
            dest="/"+PAIRS[owner][lang]
            assert page.goto(origin+"/about.html").status==200
            guide_link(page,dest).press("Enter")
            page.wait_for_url(origin+dest)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
            expect(page.locator('main a[href="'+target+'"]')).to_have_count(1)
            page.locator('main a[href="'+target+'"]').press("Enter")
            page.wait_for_url(origin+target)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
            expect(page.locator('main a[href="'+dest+'"]')).to_have_count(1)
            assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.locator('main a[href="'+dest+'"]').press("Enter")
            page.wait_for_url(origin+dest)
            assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.locator("main .enquiry-cta a").press("Enter")
            page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
            expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            label=Path(directory).name
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        check(browser,origin,width,lang)
                        print(f"{label}: {lang} {width}px two native museum/transport journeys passed")
        browser.close()
