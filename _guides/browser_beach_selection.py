"""Public beach decisions on existing owners, no-JS and no external submission."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_decisions import SUPPORT

SITE=site_manifest()
CFG=SITE["beach_choices"]
ROUTES={
 "public-beach-comparison":{"en":"/guides/antibes-public-beach-facilities.html","fr":"/fr/guides/plages-publiques-antibes-equipements.html"},
 "antibes-with-toddlers":SITE["travel_release"]["routes"]["antibes-with-toddlers"],
 "beach-old-town-stay-antibes":{lang:p["route"] for item in SITE["stay_decisions"]["pages"]
                               if item["id"]=="beach-old-town-stay-antibes" for lang,p in item["locales"].items()}
}
def check(browser,origin,width,lang):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=False,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET"
                   and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        path=CFG["page"]["locales"][lang]["route"]
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,path).press("Enter")
        page.wait_for_url(origin+path)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
        block=page.locator("main .beach-decision")
        expect(block.locator("article")).to_have_count(4)
        expect(block.locator("details[open]")).to_have_count(2)
        for table in block.locator("table.travel-choices").all():
            expect(table.locator('th[scope="row"]')).to_have_count(3)
            assert table.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        salis=block.locator("article").filter(has=page.get_by_role("heading",name="Salis",exact=True))
        expect(salis).to_contain_text("PLAGE DE LA SALIS 1")
        expect(salis).to_contain_text("PLAGE DE LA SALIS 2")
        sand=block.locator("details").first
        sand.locator("summary").press("Enter")
        expect(salis).to_be_hidden()
        sand.locator("summary").press("Enter")
        expect(salis).to_be_visible()
        other="fr" if lang=="en" else "en"
        page.locator(f'main a[lang="{other}"]').press("Enter")
        page.wait_for_url(origin+CFG["page"]["locales"][other]["route"])
        page.locator(f'main a[lang="{lang}"]').press("Enter")
        page.wait_for_url(origin+path)
        for name, routes in ROUTES.items():
            dest=routes[lang]
            block.locator(f'a[href="{dest}"]').press("Enter")
            page.wait_for_url(origin+dest)
            expect(page.locator("html")).to_have_attribute("lang",lang)
            module=page.locator("main .beach-planning")
            expect(module).to_be_visible()
            if name=="public-beach-comparison":
                expect(module.locator('a[href*="la-handiplage-dantibes"]')).to_have_count(1)
            module.locator(f'a[href="{path}"]').press("Enter")
            page.wait_for_url(origin+path)
        planner,_,inquiry,_=SUPPORT[lang]
        block.locator(f'a[href="{planner}"]').press("Enter")
        page.wait_for_url(origin+planner)
        page.go_back()
        block.locator(f'a[href="{inquiry}"]').press("Enter")
        page.wait_for_url(origin+inquiry)
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        check(browser,origin,width,lang)
                        print(f"{Path(directory).name}: {lang} {width}px passed")
        browser.close()
