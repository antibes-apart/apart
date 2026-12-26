"""Bilingual January-to-museum guide journey and exact access-window boundaries."""
from pathlib import Path
import shutil
import sys

from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from test_picasso_january import ACCESS, CLAUDE, PARTIAL, FALLBACK, JAN_FALLBACK, TICKET, EXHIBITION

JAN = {"en": "/guides/antibes-in-january.html", "fr": "/fr/guides/antibes-en-janvier.html"}
MUSEUM = {"en": "/guides/picasso-museum-antibes.html", "fr": "/fr/guides/picasso-museum-antibes.html"}

def verify_page(page, routes, lang):
    expect(page.locator("html")).to_have_attribute("lang", lang)
    expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + routes[lang])
    for code, path in routes.items():
        expect(page.locator(f'link[hreflang="{code}"]')).to_have_attribute("href", ORIGIN + path)
    assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
    expect(page.locator("main .enquiry-cta a")).to_have_count(1)

def check(browser, origin, width, lang, exhibit, access, use_js):
    with browser.new_context(viewport={"width": width, "height": 780},
                             java_script_enabled=use_js, is_mobile=width < 500,
                             has_touch=width < 500, service_workers="block") as ctxt:
        ctxt.route("**/*", lambda route: route.continue_()
                   if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                   and "/api/enquiry" not in route.request.url else route.abort())
        page = ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin + "/about.html").status == 200
        guide_link(page, JAN[lang]).press("Enter")
        page.wait_for_url(origin + JAN[lang])
        verify_page(page, JAN, lang)
        main = page.locator("main")
        assert (ACCESS[lang] in main.inner_text()) == access
        assert (JAN_FALLBACK[lang] in main.inner_text()) != access
        expect(main.locator(f'a[href="{TICKET}"]')).to_have_count(1)
        main.locator(f'a[href="{MUSEUM[lang]}"]').press("Enter")
        page.wait_for_url(origin + MUSEUM[lang])
        verify_page(page, MUSEUM, lang)
        main = page.locator("main")
        for text, state in ((CLAUDE[lang], exhibit), (PARTIAL[lang], access),
                            (ACCESS[lang], access), (FALLBACK[lang], not access)):
            assert (text in main.inner_text()) == state, (lang, text, state)
        expect(main.locator(f'a[href="{EXHIBITION}"]')).to_have_count(int(exhibit))
        expect(main.locator(f'a[href="{TICKET}"]')).to_have_count(1)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin + "/contact.html" + ("?lang=fr" if lang == "fr" else "") + "#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory = Path(raw)
            exhibit = directory.name == "2027-01-10"
            access = directory.name in ("2027-01-10", "2027-01-24")
            with serve(directory) as origin:
                for width in (320, 390, 1280):
                    for lang in ("en", "fr"):
                        for use_js in (False, True):
                            check(browser, origin, width, lang, exhibit, access, use_js)
                            print(f"{directory.name}: {width}px {lang} js={use_js} GET-only passed")
        browser.close()
