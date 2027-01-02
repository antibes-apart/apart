"""GET-only visits through existing About guide discovery to the map and locale switch."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright,expect
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from stay_decisions import SUPPORT
from test_venue_map import ROUTES,TITLES,STATES,MARKERS

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    n=0
    for directory in sys.argv[1:]:
        _,active=STATES[Path(directory).name]
        with serve(Path(directory)) as origin:
            for width in (320,390,1280):
                for lang,route in ROUTES.items():
                    for js in (False,True):
                        with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,service_workers="block") as ctxt:
                            ctxt.route("**/*",lambda req:req.continue_() if req.request.method=="GET" and req.request.url.startswith(origin+"/") else req.abort())
                            page=ctxt.new_page()
                            assert page.goto(origin+"/about.html").status==200
                            guide_link(page,route).press("Enter")
                            page.wait_for_url(origin+route)
                            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+route)
                            box=page.locator("main section").filter(has=page.get_by_role("heading",name=TITLES[lang],exact=True))
                            expect(box).to_have_count(1)
                            for source in ("antipolis-palais-des-congres-dantibes","Comment-se-rendre-a-Antipolis","tarifs-acces-et-horaires","sophia-antipolis-1ere-technopole-deurope","/ligne/ligne-a"):
                                expect(box.locator(f'a[href*="{source}"]')).to_have_count(1)
                            for marker in MARKERS[lang]:
                                assert (marker in box.inner_text())==active,(directory,lang,marker)
                            assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
                            other="fr" if lang=="en" else "en"
                            page.locator(f'main a[lang="{other}"]').press("Enter")
                            page.wait_for_url(origin+ROUTES[other])
                            page.locator(f'main a[lang="{lang}"]').press("Enter")
                            page.wait_for_url(origin+route)
                            _,_,inquiry,_=SUPPORT[lang]
                            page.locator(f'main .enquiry-cta a[href="{inquiry}"]').press("Enter")
                            page.wait_for_url(origin+inquiry)
                            expect(page.locator("#enquiry")).to_have_count(1)
                            n+=1
                            print(directory,lang,width,js,"PASS",flush=True)
    print(n,"browser journeys passed")
