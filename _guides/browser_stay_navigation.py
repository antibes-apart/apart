"""GET-only selector navigation across six existing owners, mobile/desktop with/without JS."""
from pathlib import Path
import shutil,sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_stay_navigation_export import ROUTES,CFG

KEY="four-day-family-car-free-stay"

def check(browser,origin,width,lang,js):
    is_fr=lang=="fr"
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        fallback="/"+ROUTES["antibes-rainy-day"][lang]
        family="/"+ROUTES[KEY][lang]
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,fallback).press("Enter")
        page.wait_for_url(origin+fallback)
        page.locator(f'main .stay-options a[href="{family}"]').press("Enter")
        page.wait_for_url(origin+family)
        for opt in CFG["options"]:
            owner=opt["plan"]
            if owner==KEY: continue
            target="/"+ROUTES[owner][lang]
            selector=page.locator("main .stay-options")
            expect(selector.locator('[aria-current="page"]')).to_have_count(1)
            assert selector.evaluate("el => el.scrollWidth <= el.clientWidth")
            selector.locator(f'a[href="{target}"]').press("Enter")
            page.wait_for_url(origin+target)
            expect(page.locator("html")).to_have_attribute("lang",lang)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
            page.locator(f'main .stay-options a[href="{family}"]').press("Enter")
            page.wait_for_url(origin+family)
        expect(page.locator("main .stay-day")).to_have_count(4)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+family)
        for locale,route in ROUTES[KEY].items():
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+route)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if is_fr else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory=Path(raw)
            with serve(directory) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            check(browser,origin,width,lang,js)
                            print(f"{directory.name}: {width}px {lang} js={js} GET-only passed")
        browser.close()
