"""Native family science decision, hill choice and inquiry links."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_family_science_export import NEW,LINKS,MONACO

def check(browser,origin,width,lang,live):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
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
        for en,fr in (("from age 10","à partir de 10 ans"),("from age 6","à partir de 6 ans"),
                      ("orange weather alerts","vigilance orange"),("renovation of its Mediterranean Aquarium","rénovation de son aquarium Méditerranée")):
            assert ((fr if lang=="fr" else en) in body)==live
        expect(page.locator('main a[href*="train/horaires/monaco/antibes"]')).to_have_count(1)
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        for peer in LINKS:
            if peer.startswith("fr/") != (lang=="fr"): continue
            page.locator(f'main a[href="/{peer}"]').press("Enter")
            page.wait_for_url(origin+"/"+peer)
            if peer==MONACO[lang]:
                text=page.locator("main").inner_text()
                assert (("rénovation de l’aquarium Méditerranée" if lang=="fr" else "renovation of the Mediterranean Aquarium") in text)==live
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
                        check(browser,origin,width,lang,label!="stale")
                        print(f"{label}: {lang} {width}px family science journey passed")
        browser.close()
