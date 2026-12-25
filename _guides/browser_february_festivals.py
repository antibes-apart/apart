"""Bilingual keyboard discovery and inquiry destination, fresh/stale, GET-only."""
from pathlib import Path
import shutil
import sys

from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from test_february_festivals import FACTS, FALLBACK, URLS

PATHS = {"en": "/guides/antibes-in-february.html",
         "fr": "/fr/guides/antibes-en-fevrier.html"}

def check(browser, origin, width, lang, live, use_js):
    path = PATHS[lang]
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=use_js, is_mobile=width < 500,
                             has_touch=width < 500, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_() if route.request.method == "GET"
                   and route.request.url.startswith(origin + "/") else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin + "/about.html").status == 200
        link = guide_link(page, path)
        expect(link).to_be_visible()
        link.press("Enter")
        page.wait_for_url(origin + path)
        expect(page.locator("html")).to_have_attribute("lang", lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + path)
        for loc, alt in PATHS.items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href", ORIGIN + alt)
        body = "\n".join(page.locator("main p:not(:has(a))").all_inner_texts())
        for fact in FACTS[lang]:
            assert (fact in body) == live, (lang, fact, live)
        assert (FALLBACK[lang] in body) != live
        for url in URLS:
            assert page.locator(f'main a[href="{url}"]').count()
        family=page.locator("main section").filter(has=page.get_by_role("heading",name="Avec des enfants : comparer tribune, promenoir et exposition" if lang=="fr" else "With children: compare seating, standing and exhibition tickets",exact=True))
        expect(family).to_have_count(1)
        for url in ("https://www.fete-du-citron.com/corsos-des-fruits-dor.html","https://www.fete-du-citron.com/Exposition-de-motifs-d-agrumes.html"):
            expect(family.locator(f'a[href="{url}"]')).to_have_count(1)
        body_ticket=family.inner_text()
        assert (("trois dimanches complets en tribune" if lang=="fr" else "all three Sunday grandstands as full") in body_ticket)==live
        assert (("salon des orchidées" if lang=="fr" else "orchid show") in body_ticket)==live
        if not live:
            assert ("Vérifiez les places actuelles" if lang=="fr" else "Check current seated and standing") in body_ticket
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        from build import site_manifest
        for key in ("nice-carnival", "menton-lemon-festival"):
            target = site_manifest()["winter_release"]["routes"][key][lang]
            link = page.locator(f'main a[href="{target}"]')
            expect(link).to_have_count(1)
            link.press("Enter")
            page.wait_for_url(origin + target)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            page.go_back()
            page.wait_for_url(origin + path)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory = Path(raw)
            live = directory.name == "holiday"
            with serve(directory) as origin:
                for width in (320, 390, 1280):
                    for lang in ("fr", "en"):
                        for use_js in (False, True):
                            check(browser, origin, width, lang, live, use_js)
                            print(f"{directory.name}: {width}px {lang} js={use_js} GET-only passed")
        browser.close()
