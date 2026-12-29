"""GET-only visitor journeys; verify the external href without sending requests."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright,expect
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from test_winter_return_directions import ROUTES

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    n=0
    for directory in sys.argv[1:]:
        with serve(Path(directory)) as origin:
            for width in (320,1280):
                for route,city in ROUTES.items():
                    route="/"+route
                    for js in (False,True):
                        with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,service_workers="block") as ctxt:
                            ctxt.route("**/*",lambda req:req.continue_() if req.request.method=="GET" and req.request.url.startswith(origin+"/") else req.abort())
                            page=ctxt.new_page()
                            assert page.goto(origin+"/about.html").status==200
                            guide_link(page,route).press("Enter")
                            page.wait_for_url(origin+route)
                            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+route)
                            expect(page.locator(f'main a[href="https://www.sncf-connect.com/train/horaires/{city}/antibes"]')).to_have_count(1)
                            expect(page.locator(f'main a[href="https://www.sncf-connect.com/train/horaires/antibes/{city}"]')).to_have_count(0)
                            assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
                            n+=1
                            print(directory,route,width,js,"PASS",flush=True)
    browser.close()
    print(n,"browser journeys passed")
