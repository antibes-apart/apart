"""Exercise the thematic hub and complementary pages without a real submission."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN, site_manifest


def verify(browser, root, preview):
    m = site_manifest()
    hub = m["semantic_navigation"]["hubs"][0]
    routes = m["travel_release"]["routes"]
    with serve(root) as origin:
        for width, js in ((320, False), (390, True), (1280, True)):
            with browser.new_context(viewport={"width": width, "height": 780},
                                     java_script_enabled=js, service_workers="block") as ctxt:
                def get_only(route):
                    req = route.request
                    assert req.method == "GET" and "/api/enquiry" not in req.url
                    route.continue_() if req.url.startswith(origin + "/") else route.abort()
                ctxt.route("**/*", get_only)
                for lang, page_def in hub["locales"].items():
                    page = ctxt.new_page()
                    page.goto(origin+"/about.html")
                    path = page_def["route"]
                    guide_link(page, path).press("Enter")
                    page.wait_for_url(origin+path)
                    expect(page.locator("html")).to_have_attribute("lang", lang)
                    expect(page.locator("main .comparison-cards a")).to_have_count(6)
                    assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
                    if preview:
                        expect(page.locator('meta[name="robots"]')).to_have_attribute("content","noindex,follow")
                        expect(page.locator('link[rel="canonical"]')).to_have_count(0)
                    else:
                        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
                        for locale, alternate in hub["locales"].items():
                            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+alternate["route"])
                    original = routes["biot"][lang]
                    other = routes["vallauris"][lang]
                    page.locator(f'main .comparison-cards a[href="{original}"]').press("Enter")
                    page.wait_for_url(origin+original)
                    page.locator(f'main .semantic-next a[href="{other}"]').press("Enter")
                    page.wait_for_url(origin+other)
                    expect(page.locator("html")).to_have_attribute("lang", lang)
                    contact = "/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry"
                    page.locator("main .enquiry-cta a").press("Enter")
                    page.wait_for_url(origin+contact)
                    expect(page.locator("#enquiry")).to_have_count(1)
                    page.close()
    print("Six bilingual About → hub → Biot → Vallauris → enquiry journeys passed; no submission.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("preview", type=Path)
    p.add_argument("fresh", type=Path)
    args = p.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        verify(browser, args.preview, True)
        verify(browser, args.fresh, False)
