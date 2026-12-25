"""No-JavaScript snow bus choices, reciprocal navigation and no-send inquiry journey."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from test_snow_bus_choice import MARKERS
from verify_snow_bus_export import NEW, LINKS

def check(browser, origin, width, lang, live, js):
    with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=js, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        dest="/"+next(x for x in NEW if x.startswith("fr/")== (lang=="fr"))
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,dest).press("Enter")
        page.wait_for_url(origin+dest)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
        for alt in NEW:
            locale="fr" if alt.startswith("fr/") else "en"
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+alt)
        body=page.locator("main").inner_text()
        for en,fr in MARKERS:
            assert ((fr if lang=="fr" else en) in body)==live
        assert (("23–24 January" if lang=="en" else "23 et 24 janvier") in body)==live
        assert ("Breil-sur-Roya" in body)==live
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        for peer in LINKS:
            if peer.startswith("fr/") != (lang=="fr"): continue
            page.locator(f'main a[href="/{peer}"]').press("Enter")
            page.wait_for_url(origin+"/"+peer)
            page.locator(f'main a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin+dest)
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
                        for js in (False, True):
                            check(browser,origin,width,lang,label in ("holiday",),js)
                            print(f"{label}: {lang} {width}px js={js} regional snow bus journey passed")
        browser.close()
