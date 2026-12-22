"""Creative visit choices and participation/collection terms expire without scripts."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from build import ORIGIN

CASES=(("guides/day-trip-biot-from-antibes.html","fr/guides/excursion-biot-depuis-antibes.html","without advance reservation","sans réservation préalable","collected after cooling","se récupère après refroidissement"),("guides/day-trip-vallauris-ceramics-from-antibes.html","fr/guides/excursion-vallauris-ceramique-depuis-antibes.html","21 rue Sicard","21 rue Sicard","an atelier visit by appointment","la visite de l’atelier sur rendez-vous"))

def check(browser,origin,width,lang,live,case):
    en,fr,claim_en,claim_fr,detail_en,detail_fr=case
    path="/"+(fr if lang=="fr" else en)
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+path).status==200
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
        for loc,alt in (("en",en),("fr",fr)):
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+"/"+alt)
        body="\n".join(page.locator("main p:not(:has(a))").all_inner_texts())
        assert ((claim_fr if lang=="fr" else claim_en) in body)==live
        assert ((detail_fr if lang=="fr" else detail_en) in body)==live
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
                        for case in CASES:
                            check(browser,origin,width,lang,label!="stale",case)
                            print(f"{label}: {lang} {width}px {case[0]} source renewal journey passed")
        browser.close()
