"""No-script visitor journeys on renewed and ended festive sources."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_festive_renewal_export import ANTIBES, MONACO, HUB

def check(browser, origin, width, path, live):
    fr = path.startswith("fr/")
    lang = "fr" if fr else "en"
    with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=False, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,"/"+path).press("Enter")
        page.wait_for_url(origin+"/"+path)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+"/"+path)
        pair = next(x for x in (ANTIBES,MONACO,HUB) if path in x)
        for alt in pair:
            locale="fr" if alt.startswith("fr/") else "en"
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+alt)
        body=page.locator("main").inner_text()
        if path in ANTIBES:
            assert (("15 h 30" if fr else "15:30") in body)==live
        if path in MONACO:
            assert (("22 h à 6 h" if fr else "22:00 to 06:00") in body)==live
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if fr else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            label=Path(directory).name
            with serve(Path(directory)) as origin:
                for width in (320,1280):
                    for path in sorted(ANTIBES|MONACO|HUB):
                        check(browser,origin,width,path,label=="renewed")
                        print(f"{label}: {path} {width}px festive journey passed")
        browser.close()
