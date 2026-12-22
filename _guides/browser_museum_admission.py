"""Native museum admission advice and unchanged five-day plan, both locales."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from test_museum_admission import PAIR
from build import ORIGIN

def check(browser,origin,width,lang,live):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        for owner,pair in PAIR.items():
            dest=pair[lang]
            assert page.goto(origin+"/about.html").status==200
            guide_link(page,dest).press("Enter")
            page.wait_for_url(origin+dest)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
            for locale,alt in pair.items():
                expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+alt)
            body=page.locator("main").inner_text()
            if owner!="picasso-museum-antibes":
                assert ("72 hours" in body or "72 heures" in body)==live
                assert ("30 days" in body or "30-day" in body or "30 jours" in body)==live
                expect(page.locator('main a[href*="museephotographie.nice.fr/tarifs/"]')).to_have_count(1)
            if owner!="nice-cimiez-museums":
                assert ("seven consecutive days" in body or "sept jours consécutifs" in body)==live
            if owner=="five-day-cultural-stay":
                expect(page.locator("main .stay-day")).to_have_count(5)
                planner="/tools/holiday-budget.html" if lang=="en" else "/fr/outils/budget-vacances.html"
                expect(page.locator(f'main .stay-tools a[href="{planner}"]')).to_have_count(1)
            assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.locator("main .enquiry-cta a").press("Enter")
            page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
            expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            label=Path(directory).name
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        check(browser,origin,width,lang,label!="stale")
                        print(f"{label}: {lang} {width}px, three museum admission journeys passed")
        browser.close()
