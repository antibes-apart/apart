"""Native About discovery, map link, locale switch, donor and inquiry journeys."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from test_antibes_map import MARKERS
from verify_antibes_map_export import NEW,LINKS

MAP="https://www.antibesjuanlespins.com/sites/antibes/files/brochures/files/plan_carte_2024-bd.pdf"
ADDRESS="https://www.antibes-juanlespins.com/plan-de-la-ville"

def check(browser,origin,width,lang,live,js):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET"
                   and route.request.url.startswith(origin+"/") else route.abort())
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
        expect(page.locator("html")).to_have_attribute("lang",lang)
        for url in (MAP,ADDRESS):
            expect(page.locator(f'main a[href="{url}"]').first).to_be_visible()
        for en,fr in MARKERS:
            assert ((fr if lang=="fr" else en) in page.locator("main").inner_text())==live
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        other="fr" if lang=="en" else "en"
        alt="/"+next(x for x in NEW if x.startswith("fr/")==(other=="fr"))
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+alt)
        page.locator(f'main a[lang="{lang}"]').press("Enter")
        page.wait_for_url(origin+dest)
        for peer in LINKS:
            if peer.startswith("fr/")!=(lang=="fr"):continue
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
        count=0
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            check(browser,origin,width,lang,Path(directory).name=="holiday",js)
                            count+=1
                            print(f"{Path(directory).name} {lang} {width}px JS={js}: passed")
        print(f"{count} actual browser journeys passed.")
        browser.close()
