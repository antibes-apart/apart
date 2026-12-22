"""Native no-script museum event discovery, date withdrawal and inquiry."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_museum_weekend_export import NEW,LINKS

def check(browser,origin,width,lang,fresh):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        dest="/"+next(x for x in NEW if x.startswith("fr/")== (lang=="fr"))
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,dest).press("Enter")
        page.wait_for_url(origin+dest)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
        for alt in NEW:
            locale="fr" if alt.startswith("fr/") else "en"
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+alt)
        expect(page.locator("main .annual-visitor-decisions li")).to_have_count(5)
        expect(page.locator('main time[datetime^="2027-01"]')).to_have_count(2 if fresh else 0)
        assert ("48 heures" in page.locator("main").inner_text() or "48 hours" in page.locator("main").inner_text())==fresh
        expect(page.locator('main a[href*="chagall/agenda/evenement/mon-week-end-aux-musees-1"]')).to_have_count(1)
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        for peer in LINKS:
            if peer.startswith("fr/") != (lang=="fr"): continue
            page.locator(f'main a[href="/{peer}"]').press("Enter")
            page.wait_for_url(origin+"/"+peer)
            page.locator(f'main a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin+dest)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        check(browser,origin,width,lang,Path(directory).name=="holiday")
                        print(f"{Path(directory).name}: {lang} {width}px museum-weekend journey passed")
        browser.close()
