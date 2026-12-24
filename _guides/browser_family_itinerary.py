"""Actual no-send family itinerary discovery, source review fallback and existing tools."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_family_itinerary_export import NEW,LINKS
from test_family_itinerary import FAMILY,FRESH,STALE

def check(browser,origin,width,lang,live,js):
    is_fr=lang=="fr"
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route: route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        dest="/"+next(x for x in NEW if x.startswith("fr/")==is_fr)
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,dest).press("Enter")
        page.wait_for_url(origin+dest)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
        expect(page.locator("main .stay-day")).to_have_count(4)
        for alt in NEW:
            locale="fr" if alt.startswith("fr/") else "en"
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+alt)
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        for peer in LINKS:
            if peer.startswith("fr/")!=is_fr: continue
            page.locator(f'main a[href="/{peer}"]').press("Enter")
            page.wait_for_url(origin+"/"+peer)
            if peer==FAMILY[lang]:
                text=page.locator("main").inner_text()
                assert (FRESH[lang] in text)==live
                assert (STALE[lang] in text)!=live
            page.locator(f'main a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin+dest)
        for tool in (("/fr/outils/itineraire.html","/fr/outils/budget-vacances.html") if is_fr else ("/tools/itinerary.html","/tools/holiday-budget.html")):
            page.locator(f'main .stay-tools a[href="{tool}"]').press("Enter")
            page.wait_for_url(origin+tool)
            page.go_back()
            page.wait_for_url(origin+dest)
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
                            check(browser,origin,width,lang,directory.name=="holiday",js)
                            print(f"{directory.name}: {width}px {lang} js={js} GET-only passed")
        browser.close()
