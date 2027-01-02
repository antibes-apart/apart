"""Actual local-host user journeys: last day, Jan 1, and both notices withdrawn."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from stay_decisions import SUPPORT
from test_museum_year_end import MARKERS

ROUTES={
    "rain":{"en":"/guides/antibes-rainy-day.html","fr":"/fr/guides/antibes-quand-il-pleut.html"},
    "picasso":{"en":"/guides/picasso-museum-antibes.html","fr":"/fr/guides/picasso-museum-antibes.html"},
    "fort":{"en":"/guides/fort-carre-antibes.html","fr":"/fr/guides/fort-carre-antibes.html"},
}
def check(browser,origin,width,lang,js,dec,jan,key):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET"
                   and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        route=ROUTES[key][lang]
        guide_link(page,route).press("Enter")
        page.wait_for_url(origin+route)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+route)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        box=page.locator("main")
        for marker,active in zip(MARKERS[lang],(dec,jan)):
            if active: expect(box).to_contain_text(marker)
            else: expect(box).not_to_contain_text(marker)
        expect(box.locator('a[href*="fermeture-intemperies-du-fort-carre"]')).to_have_count(1 if dec else 0)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        other="fr" if lang=="en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+ROUTES[key][other])
        page.locator(f'main a[lang="{lang}"]').press("Enter")
        page.wait_for_url(origin+route)
        _,_,inquiry,_=SUPPORT[lang]
        page.locator(f'main .enquiry-cta a[href="{inquiry}"]').press("Enter")
        page.wait_for_url(origin+inquiry)
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        count=0
        for directory in sys.argv[1:]:
            label=Path(directory).name
            with serve(Path(directory)) as origin:
                for width in (320,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            for key in ROUTES:
                                check(browser,origin,width,lang,js,label=="last-day",label in ("last-day","holiday"),key)
                                count+=1
                                print(f"{label} {key} {lang} {width}px JS={js}: passed")
        print(f"{count} actual browser journeys passed.")
        browser.close()
