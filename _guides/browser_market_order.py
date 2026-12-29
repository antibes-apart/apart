"""GET-only mobile and desktop visitor checks through the existing guide entry point."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright,expect
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from test_market_order import CONFIG,STATES

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    n=0
    for directory in sys.argv[1:]:
        _,active=STATES[Path(directory).name]
        with serve(Path(directory)) as origin:
            for width in (320,1280):
                for i,route in enumerate(CONFIG["paths"]):
                    route="/"+route
                    for js in (False,True):
                        with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,service_workers="block") as ctxt:
                            ctxt.route("**/*",lambda req:req.continue_() if req.request.method=="GET" and req.request.url.startswith(origin+"/") else req.abort())
                            page=ctxt.new_page()
                            assert page.goto(origin+"/about.html").status==200
                            guide_link(page,route).press("Enter")
                            page.wait_for_url(origin+route)
                            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+route)
                            body=page.locator("main").inner_text()
                            assert (CONFIG["markers"][i] in body)==active
                            assert (CONFIG["safe"][i] in body)==active
                            assert (CONFIG["fallback"][i] in body)==(not active)
                            assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
                            n+=1
                            print(directory,route,width,js,"PASS",flush=True)
    browser.close()
    print(n,"browser journeys passed")
