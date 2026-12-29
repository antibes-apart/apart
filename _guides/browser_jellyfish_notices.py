"""GET-only visits through existing About links and locale switching."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from stay_decisions import SUPPORT
from test_jellyfish_notices import PATHS,MARKERS,STALE

def check(browser,origin,width,lang,js,active):
    route="/"+PATHS[lang]
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda req:req.continue_() if req.request.method=="GET"
                   and req.request.url.startswith(origin+"/") else req.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,route).press("Enter")
        page.wait_for_url(origin+route)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+route)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        box=page.locator(".beach-supervision")
        expect(box).to_be_visible()
        for source in ("/les-actions-de-lutte","datePub=27%2F06%2F2024"):
            expect(box.locator(f'a[href*="{source}"]')).to_have_count(1)
        for marker in MARKERS[lang][:2]:
            assert (marker in box.inner_text())==active
        expect(box).to_contain_text(MARKERS[lang][2])
        for marker in STALE[lang]:
            assert (marker in box.inner_text())== (not active)
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        other="fr" if lang=="en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+"/"+PATHS[other])
        expect(page.locator(".beach-supervision")).to_be_visible()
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
                            check(browser,origin,width,lang,js,Path(directory).name in ("current","last-day","holiday"))
                            count+=1
                            print(f"{Path(directory).name} {lang} {width}px JS={js}: passed",flush=True)
        print(f"{count} actual browser journeys passed.")
        browser.close()
