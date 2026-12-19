"""Read-only keyboard and no-JS checks of the comparison in preview/fresh/stale."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest

COMPARISON = site_manifest()["annual_comparisons"]["comparisons"][0]

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    for i, root in enumerate(sys.argv[1:]):
        with serve(Path(root)) as origin:
            for width, js in ((320, False), (390, True), (1280, True)):
                with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=js,
                                         service_workers="block") as ctxt:
                    def get_only(route):
                        req = route.request
                        assert req.method == "GET" and "/api/enquiry" not in req.url
                        route.continue_() if req.url.startswith(origin+"/") else route.abort()
                    ctxt.route("**/*", get_only)
                    for lang, page_data in COMPARISON["locales"].items():
                        path = page_data["route"]
                        p = ctxt.new_page()
                        p.goto(origin+"/about.html")
                        guide_link(p,path).press("Enter")
                        p.wait_for_url(origin+path)
                        expect(p.locator("html")).to_have_attribute("lang",lang)
                        expect(p.locator("main .event-comparison a")).to_have_count(4)
                        assert "2027" not in p.locator("main").inner_text()
                        assert p.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
                        if i==0:
                            expect(p.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                        else:
                            expect(p.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
                            for loc,alt in COMPARISON["locales"].items():
                                expect(p.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+alt["route"])
                        g = p.locator('main .event-comparison a[href^="/"]').first
                        href = g.get_attribute("href")
                        g.press("Enter")
                        p.wait_for_url(origin+href)
                        p.go_back()
                        inquiry = "/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry"
                        p.locator("main .enquiry-cta a").press("Enter")
                        p.wait_for_url(origin+inquiry)
                        expect(p.locator("#enquiry")).to_have_count(1)
                        p.close()
    print("18 preview/fresh/stale comparison → existing guide → enquiry journeys passed with no submission.")
