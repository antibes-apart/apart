"""GET-only current/expired museum choice with canonical and no-send inquiry checks."""
from pathlib import Path
import shutil,sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_cimiez_chagall_export import ROUTES
from test_cimiez_chagall_choice import MARKERS,FALLBACKS,SOURCES

def check(browser,origin,width,lang,js,live):
    fr=lang=="fr"
    target="/"+ROUTES[lang]
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page();page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,target).press("Enter");page.wait_for_url(origin+target)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
        for locale,route in ROUTES.items():
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+route)
        section=page.locator("main section").filter(has=page.get_by_role("heading",name="Matisse et Chagall : organiser les visites dans le bon ordre" if fr else "Matisse and Chagall: plan the museum stops in order",exact=True))
        expect(section).to_have_count(1)
        body=section.inner_text()
        for marker in MARKERS[lang]: assert (marker in body)==live
        for fallback in FALLBACKS[lang]: assert (fallback in body)==(not live)
        for url in SOURCES: assert section.locator(f'a[href="{url}"]').count()>=1
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if fr else "")+"#enquiry")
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
                            check(browser,origin,width,lang,js,directory.name=="holiday")
                            print(f"{directory.name}: {width}px {lang} js={js} GET-only passed")
        browser.close()
