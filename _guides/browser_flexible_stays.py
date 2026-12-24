"""Native selector to flexible itinerary, old tool and inquiry; no external request or POST."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest

ALL=site_manifest()
PLANS=[x for x in ALL["stay_itineraries"]["plans"] if x["theme"] in {"short-weekend","coast-markets"}]
ENTRY=ALL["travel_release"]["routes"]["antibes-rainy-day"]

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
                    for plan in PLANS:
                        for lang in ("en","fr"):
                            page=ctxt.new_page()
                            target=plan["locales"][lang]["route"]
                            page.goto(origin+"/about.html")
                            guide_link(page,ENTRY[lang]).press("Enter")
                            page.wait_for_url(origin+ENTRY[lang])
                            selector=page.locator("main .stay-options")
                            expect(selector).to_have_count(1)
                            expect(selector.locator('a[href^="/"]')).to_have_count(5)
                            assert selector.evaluate("el => el.scrollWidth <= el.clientWidth")
                            selector.locator(f'a[href="{target}"]').press("Enter")
                            page.wait_for_url(origin+target)
                            expect(page.locator("html")).to_have_attribute("lang",lang)
                            expect(page.locator("main .stay-day")).to_have_count(plan["duration"])
                            expect(page.locator("main .stay-options a[href*='meteofrance.com']")).to_have_count(1)
                            if i==0:
                                expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                            else:
                                expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
                                for loc,x in plan["locales"].items():
                                    expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+x["route"])
                            planner="/fr/outils/itineraire.html" if lang=="fr" else "/tools/itinerary.html"
                            inquiry="/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry"
                            page.locator(f'main .stay-tools a[href="{planner}"]').press("Enter")
                            page.wait_for_url(origin+planner)
                            page.go_back()
                            page.locator("main .enquiry-cta a").press("Enter")
                            page.wait_for_url(origin+inquiry)
                            expect(page.locator("#enquiry")).to_have_count(1)
                            page.close()
                            checks+=1
    print(f"{checks} flexible stay About → local fallback → selected itinerary → existing planner/inquiry paths, no submission.")
