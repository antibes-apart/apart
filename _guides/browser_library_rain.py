"""Real browser journeys on both bilingual free/rainy guide owners."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from stay_decisions import SUPPORT
from test_library_rain import ACTIVE,FALLBACK

ROUTES={
    "rain":{"en":"/guides/antibes-rainy-day.html","fr":"/fr/guides/antibes-quand-il-pleut.html"},
    "free":{"en":"/guides/free-things-to-do-antibes.html","fr":"/fr/guides/activites-gratuites-antibes.html"},
}
TITLES={
    "rain":{"en":"A quiet reading break in central Antibes","fr":"Une pause lecture tranquille dans le centre"},
    "free":{"en":"An indoor reading option","fr":"Une option de lecture à l’abri"},
}
def check(browser,origin,width,lang,js,active,key):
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
        box=page.locator("main section").filter(has=page.get_by_role("heading",name=TITLES[key][lang],exact=True))
        expect(box).to_have_count(1)
        expect(box).to_be_visible()
        for source in ("20-ans-de-belles-histoire-a-la-mediatheque-camus","le-reseau-des-mediatheques/le-reseau-des-mediatheques"):
            expect(box.locator(f'a[href*="{source}"]')).to_have_count(1)
        for marker in ACTIVE[lang]:
            if active: expect(box).to_contain_text(marker)
            else: expect(box).not_to_contain_text(marker)
        for marker in FALLBACK[lang]:
            if active: expect(box).not_to_contain_text(marker)
            else: expect(box).to_contain_text(marker)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        other="fr" if lang=="en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+ROUTES[key][other])
        expect(page.get_by_role("heading",name=TITLES[key][other],exact=True)).to_be_visible()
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
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            for key in ROUTES:
                                check(browser,origin,width,lang,js,Path(directory).name=="holiday",key)
                                count+=1
                                print(f"{Path(directory).name} {key} {lang} {width}px JS={js}: passed")
        print(f"{count} actual browser journeys passed.")
        browser.close()
