"""GET-only no-JavaScript journeys through actual Paris-clock Jekyll builds."""
from pathlib import Path
import sys
from browser_checks import serve
from browser_guide_discovery import guide_link
from playwright.sync_api import sync_playwright,expect
from build import ORIGIN
ROUTES={"en":"/guides/french-riviera-transport-pass.html","fr":"/fr/guides/pass-transports-cote-azur.html"}
MARKERS={"en":"From 31 December 2026 to 4 January 2027 inclusive","fr":"Du 31 décembre 2026 au 4 janvier 2027 inclus"}
WARNINGS={"en":"not a suspension of bus services","fr":"pas une suspension des bus"}
APP={"en":"do not assume it sells the regional SudAzur Explore pass","fr":"ne supposez pas qu’elle vend le pass régional SudAzur Explore"}
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    n=0
    for directory in sys.argv[1:]:
        visible=Path(directory).name in ("upcoming","holiday","last-day")
        with serve(Path(directory)) as origin:
            for width in (320,390,1280):
                for lang,route in ROUTES.items():
                    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
                        ctxt.route("**/*",lambda req:req.continue_() if req.request.method=="GET" and req.request.url.startswith(origin+"/") else req.abort())
                        page=ctxt.new_page()
                        assert page.goto(origin+"/about.html").status==200
                        guide_link(page,route).press("Enter")
                        page.wait_for_url(origin+route)
                        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+route)
                        for locale,dest in ROUTES.items():
                            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+dest)
                        main=page.locator("main")
                        expect(main.locator('a[href*="ventes-en-agences-commerciales-et-dat-impossibles-du-31-12-au-04-01"]')).to_have_count(int(visible))
                        expect(main.locator('a[href*="acheter-mon-titre-en-ligne"]')).to_have_count(int(visible))
                        for phrase in (MARKERS[lang],WARNINGS[lang],APP[lang]):
                            assert (phrase in main.inner_text())==visible,(directory,lang,phrase)
                        assert main.evaluate("el => el.scrollWidth <= el.clientWidth")
                        main.locator(".enquiry-cta a").press("Enter")
                        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
                        expect(page.locator("#enquiry")).to_have_count(1)
                        n+=1
                        print(directory,lang,width,"PASS",flush=True)
    print(n,"browser journeys passed")
