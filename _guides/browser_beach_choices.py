"""Native beach surface disclosures and existing planning hooks, without live inquiry."""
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
 **SITE["travel_release"]["routes"],
 "public-beach-comparison":{"en":"/guides/antibes-public-beach-facilities.html","fr":"/fr/guides/plages-publiques-antibes-equipements.html"},
 "beach-old-town-stay-antibes":{lang:p["route"] for p in SITE["stay_decisions"]["pages"]
                               if p["id"]=="beach-old-town-stay-antibes" for lang,p in p["locales"].items()},
}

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
                                initial=page.locator("main .beach-planning")
                                expect(initial).to_have_count(1)
                                for key in item["sources"]:
                                    u=CFG["sources"][key]["url"]
                                    expect(initial.locator(f'a[href="{u}"]')).to_have_count(1)
                                initial.locator(f'a[href="{path}"]').press("Enter")
                                page.wait_for_url(origin+path)
                            expect(page.locator("html")).to_have_attribute("lang",lang)
                            block=page.locator("main .beach-decision")
                            expect(block.locator("article")).to_have_count(4)
                            expect(block.locator("table.travel-choices")).to_have_count(4)
                            expect(block.locator("details[open]")).to_have_count(2)
                            assert block.evaluate("el => el.scrollWidth <= el.clientWidth")
                            disclosure=block.locator("details").last
                            summary=disclosure.locator("summary")
                            summary.press("Enter")
                            expect(disclosure.locator("article")).to_be_hidden()
                            summary.press("Enter")
                            expect(disclosure.locator("article")).to_be_visible()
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
    print(f"{checks} coastal decision → native surface choice → existing planner/inquiry paths, no submission.")
