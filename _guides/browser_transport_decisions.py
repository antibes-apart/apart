"""Verify transport fallback owners via native navigation and the unchanged inquiry."""
from pathlib import Path
import shutil
import sys

from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest
from stay_decisions import SUPPORT

CONFIG=site_manifest()["transport_decisions"]
ROUTES={
 "riviera-ter-day-trips": {"en":"/guides/french-riviera-without-car-ter.html","fr":"/fr/guides/cote-azur-sans-voiture-ter.html"},
 "nice-airport-antibes-train": {"en":"/guides/nice-airport-to-antibes-by-train.html","fr":"/fr/guides/aeroport-nice-antibes-en-train.html"},
 "biot": {"en":"/guides/day-trip-biot-from-antibes.html","fr":"/fr/guides/excursion-biot-depuis-antibes.html"},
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
                    for mod in CONFIG["modules"]:
                        for lang in ("en","fr"):
                            page=ctxt.new_page()
                            planner,_,inquiry,_=SUPPORT[lang]
                            owner=ROUTES[mod["owner"]][lang]
                            target=CONFIG["decision"]["locales"][lang]["route"]
                            page.goto(origin+"/about.html")
                            guide_link(page,owner).press("Enter")
                            page.wait_for_url(origin+owner)
                            module=page.locator("main .transport-resolution")
                            expect(module).to_have_count(1)
                            assert module.evaluate("el => el.scrollWidth <= el.clientWidth")
                            for leg in mod["legs"]:
                                source=CONFIG["legs"][leg]["source"]
                                url=CONFIG["sources"][source]["urls"][lang]
                                assert module.locator(f'a[href="{url}"]').count() >= 1
                            module.locator(f'a[href="{target}"]').press("Enter")
                            page.wait_for_url(origin+target)
                            expect(page.locator("html")).to_have_attribute("lang",lang)
                            expect(page.locator("main .transport-decision h3")).to_have_count(3)
                            if i==0:
                                expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                            else:
                                expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
                                for loc,x in CONFIG["decision"]["locales"].items():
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
    print(f"{checks} transport About → existing owner → decision → existing planner/inquiry paths, no submission.")
