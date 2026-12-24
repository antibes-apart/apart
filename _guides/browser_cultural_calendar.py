"""GET-only keyboard journeys and responsive calendar table, fresh/stale."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from test_cultural_calendar import PAGES, FACTS, FALLBACK
from build import ORIGIN

def check(browser,origin,width,lang,live,use_js):
    path=PAGES[lang]
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=use_js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET"
                   and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        link=guide_link(page,path)
        expect(link).to_be_visible()
        link.press("Enter")
        page.wait_for_url(origin+path)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
        for loc,alt in PAGES.items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+alt)
        table=page.locator("main table.travel-choices")
        expect(table.locator("th[scope=row]")).to_have_count(5)
        body=table.inner_text()
        for fact in FACTS[lang]:
            assert (fact in body)==live,(lang,fact,live)
        assert (FALLBACK[lang] in body)!=live
        assert table.evaluate("el => el.scrollWidth <= el.clientWidth")
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        expect(page.locator("main .stay-day")).to_have_count(5)
        planner="/tools/holiday-budget.html" if lang=="en" else "/fr/outils/budget-vacances.html"
        expect(page.locator(f'main .stay-tools a[href="{planner}"]')).to_have_count(1)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory=Path(raw)
            with serve(directory) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for use_js in (False,True):
                            check(browser,origin,width,lang,directory.name!="stale",use_js)
                            print(f"{directory.name}: {width}px {lang} js={use_js} GET-only passed")
        browser.close()
