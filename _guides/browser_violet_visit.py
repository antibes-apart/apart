"""Actual no-send bilingual browser journeys for current and fallback Violet visitor decision."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from stay_decisions import SUPPORT

ROUTES={"en":"/guides/violet-festival-tourrettes.html","fr":"/fr/guides/fete-violettes-tourrettes-sur-loup.html"}
MARKERS={"en":"6–7 March 2027","fr":"6 et 7 mars 2027"}
HOURS={"en":"10:00–12:30","fr":"10 h à 12 h 30"}

def check(browser,origin,width,lang,js,active):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET"
                   and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,ROUTES[lang]).press("Enter")
        page.wait_for_url(origin+ROUTES[lang])
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+ROUTES[lang])
        box=page.locator(".violet-visit-decision")
        expect(box).to_be_visible()
        for source in ("fete-des-violettes-tourrettes-sur-loup-fr-2945918","musee-la-bastide-aux-violettes-2993640"):
            expect(box.locator(f'a[href*="{source}"]')).to_have_count(1)
        if active:
            expect(box).to_contain_text(MARKERS[lang])
            expect(box).to_contain_text(HOURS[lang])
        else:
            expect(box).not_to_contain_text(MARKERS[lang])
            expect(box).not_to_contain_text(HOURS[lang])
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        other="fr" if lang=="en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+ROUTES[other])
        expect(page.locator(".violet-visit-decision")).to_be_visible()
        page.locator(f'main a[lang="{lang}"]').press("Enter")
        page.wait_for_url(origin+ROUTES[lang])
        _,_,inquiry,_=SUPPORT[lang]
        page.locator(f'main .enquiry-cta a[href="{inquiry}"]').press("Enter")
        page.wait_for_url(origin+inquiry)
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        count=0
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            check(browser,origin,width,lang,js,Path(directory).name=="holiday")
                            count+=1
                            print(f"{Path(directory).name} {lang} {width}px JS={js}: passed")
        print(f"{count} actual browser journeys passed.")
        browser.close()
