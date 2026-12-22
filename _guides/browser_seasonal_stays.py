"""Keyboard link paths through seasonal index and localized inquiry, with GET only."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_decisions import SUPPORT

SITE=site_manifest()
CFG=SITE["seasonal_stays"]
ROUTES={**SITE["travel_release"]["routes"], **SITE["annual_release"]["routes"],
        SITE["beach_choices"]["page"]["id"]:{l:v["route"] for l,v in SITE["beach_choices"]["page"]["locales"].items()}}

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
                    for item in [None,*CFG["modules"]]:
                        for lang in ("en","fr"):
                            page=ctxt.new_page()
                            planner,_,inquiry,_=SUPPORT[lang]
                            path=CFG["page"]["locales"][lang]["route"]
                            start=ROUTES[item["owner"]][lang] if item else path
                            page.goto(origin+"/about.html")
                            guide_link(page,start).press("Enter")
                            page.wait_for_url(origin+start)
                            if item:
                                initial=page.locator("main .annual-planning a")
                                expect(initial).to_have_attribute("href",path+"#"+item["season"])
                                initial.press("Enter")
                                page.wait_for_url(origin+path+"#"+item["season"])
                            expect(page.locator("html")).to_have_attribute("lang",lang)
                            block=page.locator("main .annual-stay")
                            expect(block.locator(".annual-season")).to_have_count(4)
                            expect(block.locator("time")).to_have_count(0)
                            assert block.evaluate("el => el.scrollWidth <= el.clientWidth")
                            for key in CFG["seasons"]:
                                expect(block.locator(f'a[href="#{key}"]')).to_have_count(1)
                                expect(block.locator("#"+key)).to_have_count(1)
                            if i==0:
                                expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                            else:
                                expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
                                for loc,x in CFG["page"]["locales"].items():
                                    expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+x["route"])
                            block.locator(f'a[href="{planner}"]').press("Enter")
                            page.wait_for_url(origin+planner)
                            page.go_back()
                            block.locator(f'a[href="{inquiry}"]').press("Enter")
                            page.wait_for_url(origin+inquiry)
                            expect(page.locator("#enquiry")).to_have_count(1)
                            page.close()
                            checks+=1
    print(f"{checks} seasonal decisions → existing planner/inquiry paths, no submission.")
