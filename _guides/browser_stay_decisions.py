"""No-JS/mobile and desktop decisions, planner and inquiry access; never send."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_decisions import SUPPORT

SITE = site_manifest()
DECISIONS = SITE["stay_decisions"]
OWNER_ROUTES = {
    **SITE["travel_release"]["routes"],
    "public-beach-comparison": {"en":"/guides/antibes-public-beach-facilities.html",
                               "fr":"/fr/guides/plages-publiques-antibes-equipements.html"},
    "antibes-car-free": {"en":"/guides/antibes-without-car.html",
                        "fr":"/fr/guides/antibes-sans-voiture.html"},
    "nice-airport-antibes-train": {"en":"/guides/nice-airport-to-antibes-by-train.html",
                                  "fr":"/fr/guides/aeroport-nice-antibes-en-train.html"},
}
PAGE = {item["id"]:item for item in DECISIONS["pages"]}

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
                    for mod in DECISIONS["modules"]:
                        for lang in ("en","fr"):
                            page=ctxt.new_page()
                            planner,_,inquiry,_=SUPPORT[lang]
                            owner=OWNER_ROUTES[mod["owner"]][lang]
                            target=PAGE[mod["decision"]]["locales"][lang]["route"]
                            page.goto(origin+"/about.html")
                            guide_link(page,owner).press("Enter")
                            page.wait_for_url(origin+owner)
                            module=page.locator("main .stay-planning")
                            expect(module).to_have_count(1)
                            assert module.evaluate("el => el.scrollWidth <= el.clientWidth")
                            module.locator(f'a[href="{target}"]').press("Enter")
                            page.wait_for_url(origin+target)
                            expect(page.locator("html")).to_have_attribute("lang",lang)
                            expect(page.locator("main .stay-decisions h3")).to_have_count(2)
                            if i==0:
                                expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                            else:
                                expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
                                for loc,x in PAGE[mod["decision"]]["locales"].items():
                                    expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+x["route"])
                            page.go_back()
                            module.locator(f'a[href="{planner}"]').press("Enter")
                            page.wait_for_url(origin+planner)
                            page.go_back()
                            module.locator(f'a[href="{inquiry}"]').press("Enter")
                            page.wait_for_url(origin+inquiry)
                            expect(page.locator("#enquiry")).to_have_count(1)
                            page.close()
                            checks+=1
    print(f"{checks} stay planning About → existing guide → decision → existing planner/inquiry paths, no submission.")
