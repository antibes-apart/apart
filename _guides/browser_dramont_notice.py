"""Actual localized Cap Dramont trailhead and notice choices in Chromium, without sending enquiries."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN

ROUTES={"en":"/guides/cap-dramont-from-antibes.html","fr":"/fr/guides/excursion-cap-dramont-depuis-antibes.html"}
SOURCES=("https://www.esterel-cotedazur.com/fiches/randonnee-cap-dramont/","https://www.saint-raphael.com/fr/loisirs/loisirs-sportifs/saint-raphael/randonnee-le-sentier-du-littoral-saint-raphael-788795/")
MARKER={"en":"650 metres","fr":"650 mètres"}
UNCERTAINTY={"en":"does not confirm that the entire loop is open","fr":"ne confirme pas l’ouverture de la boucle entière"}
FALLBACK={"en":"Check the latest Saint-Raphaël trail notice","fr":"Vérifiez le dernier avis de Saint-Raphaël"}

def check(browser,origin,width,lang,js,active):
    with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        dest=ROUTES[lang]
        guide_link(page,dest).press("Enter")
        page.wait_for_url(origin+dest)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
        for loc,uri in ROUTES.items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+uri)
        for source in SOURCES:
            expect(page.locator(f'main a[href="{source}"]')).to_have_count(2)
        if active:
            expect(page.locator("main")).to_contain_text(MARKER[lang])
            expect(page.locator("main")).to_contain_text(UNCERTAINTY[lang])
            expect(page.locator("main")).not_to_contain_text(FALLBACK[lang])
        else:
            expect(page.locator("main")).not_to_contain_text(MARKER[lang])
            expect(page.locator("main")).not_to_contain_text(UNCERTAINTY[lang])
            expect(page.locator("main")).to_contain_text(FALLBACK[lang])
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        other="fr" if lang=="en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+ROUTES[other])
        page.locator(f'main a[lang="{lang}"]').press("Enter")
        page.wait_for_url(origin+dest)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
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
