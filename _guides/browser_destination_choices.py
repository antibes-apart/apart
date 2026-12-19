"""Keyboard/localized destination research and link walks; no inquiry submission."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_decisions import SUPPORT

SITE=site_manifest()
CONF=SITE["destination_choices"]
ROUTES={
 **SITE["travel_release"]["routes"],
 **{hub["id"]:{lang:x["route"] for lang,x in hub["locales"].items()}
    for hub in SITE["semantic_navigation"]["hubs"]},
}
ENTRIES=[(p, {lang:v["route"] for lang,v in p["locales"].items()}, True) for p in CONF["destinations"]]+[
 (x, ROUTES[x["owner"]], False) for x in CONF["modules"]]

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
    checks=0
    for i, root in enumerate(sys.argv[1:]):
        with serve(Path(root)) as origin:
            for width, js in ((320, False), (390, True), (1280, False), (1280, True)):
                with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=js,
                                         service_workers="block") as ctxt:
                    def get_only(route):
                        req=route.request
                        assert req.method=="GET" and "/api/enquiry" not in req.url
                        route.continue_() if req.url.startswith(origin+"/") else route.abort()
                    ctxt.route("**/*", get_only)
                    for item, routes, new in ENTRIES:
                        for lang in ("en","fr"):
                            page=ctxt.new_page()
                            planner,_,inquiry,_=SUPPORT[lang]
                            path=routes[lang]
                            page.goto(origin+"/about.html")
                            guide_link(page,path).press("Enter")
                            page.wait_for_url(origin+path)
                            expect(page.locator("html")).to_have_attribute("lang",lang)
                            block=page.locator("main .destination-choice" if new else "main .destination-planning")
                            expect(block).to_have_count(1)
                            expect(block.locator("h3")).to_have_count(3 if new else len(item["choices"]))
                            expect(block.locator("time")).to_have_count(0)
                            assert block.evaluate("el => el.scrollWidth <= el.clientWidth")
                            for key in item["sources"]:
                                href=CONF["sources"][key]["url"]
                                expect(block.locator(f'a[href="{href}"]')).to_have_count(1)
                            if i==0:
                                expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                            else:
                                expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
                                if new:
                                    for loc,x in routes.items():
                                        expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+x)
                            block.locator(f'a[href="{planner}"]').press("Enter")
                            page.wait_for_url(origin+planner)
                            page.go_back()
                            block.locator(f'a[href="{inquiry}"]').press("Enter")
                            page.wait_for_url(origin+inquiry)
                            expect(page.locator("#enquiry")).to_have_count(1)
                            page.close()
                            checks+=1
    print(f"{checks} destination decisions → existing planner/inquiry paths, no submission.")
