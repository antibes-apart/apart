"""Check static plan and unchanged budget/inquiry using keyboard navigation."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest


def verify(browser, root, preview):
    with serve(root) as origin:
        for width, js in ((320, False), (390, True), (1280, True)):
            with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=js,
                                     service_workers="block") as ctxt:
                def get_only(route):
                    req=route.request
                    assert req.method=="GET" and "/api/enquiry" not in req.url
                    route.continue_() if req.url.startswith(origin+"/") else route.abort()
                ctxt.route("**/*", get_only)
                for plan in site_manifest()["stay_itineraries"]["plans"]:
                    if plan["theme"] not in {"car-free", "culture"}:
                        continue  # The new flexibility cases have their own exact browser harness.
                    for lang, locale in plan["locales"].items():
                        page = ctxt.new_page()
                        page.goto(origin+"/about.html")
                        path = locale["route"]
                        guide_link(page,path).press("Enter")
                        page.wait_for_url(origin+path)
                        expect(page.locator("html")).to_have_attribute("lang",lang)
                        expect(page.locator("main .stay-day")).to_have_count(plan["duration"])
                        expect(page.locator("main .stay-day a")).to_have_count(2*plan["duration"])
                        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
                        if preview:
                            expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                            expect(page.locator('link[rel="canonical"]')).to_have_count(0)
                        else:
                            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
                            for loc, alt in plan["locales"].items():
                                expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+alt["route"])
                        g = page.locator("main .stay-day a").first
                        href = g.get_attribute("href")
                        g.press("Enter")
                        page.wait_for_url(origin+href)
                        page.go_back()
                        tool = "/tools/holiday-budget.html" if lang=="en" else "/fr/outils/budget-vacances.html"
                        page.locator(f'main .stay-tools a[href="{tool}"]').press("Enter")
                        page.wait_for_url(origin+tool)
                        page.go_back()
                        inquiry = "/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry"
                        page.locator("main .enquiry-cta a").press("Enter")
                        page.wait_for_url(origin+inquiry)
                        expect(page.locator("#enquiry")).to_have_count(1)
                        page.close()
    print("12 multi-day About→plan→guide→budget→inquiry journeys passed; no submission.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("preview",type=Path); p.add_argument("fresh",type=Path)
    a=p.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        verify(browser,a.preview,True)
        verify(browser,a.fresh,False)
