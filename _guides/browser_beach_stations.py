"""Check the localized station enrichment from the real homepage and About entry points."""
import argparse
from contextlib import nullcontext
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from build import ORIGIN

ROUTES = {
    "en": ("/guides/antibes-without-car.html", "/guides/antibes-public-beach-facilities.html",
           "/tools/itinerary.html", "/contact.html#enquiry", "Which station for a beach trip?"),
    "fr": ("/fr/guides/antibes-sans-voiture.html", "/fr/guides/plages-publiques-antibes-equipements.html",
           "/fr/outils/itineraire.html", "/contact.html?lang=fr#enquiry", "Quelle gare choisir pour aller à la plage ?")
}


def journey(browser, origin, width, locale, use_js, screens, release):
    with browser.new_context(viewport={"width": width, "height": 750}, java_script_enabled=use_js,
                             is_mobile=width < 500, has_touch=width < 500, service_workers="block") as context:
        requests = []

        def route(request_route):
            request = request_route.request
            requests.append((request.method, request.url))
            if request.method == "GET" and request.url.startswith(origin + "/"):
                request_route.continue_()
            else:
                request_route.abort()

        context.route("**/*", route)
        page = context.new_page()
        route_url, comparison, planner, enquiry, heading = ROUTES[locale]
        assert page.goto(origin + ("/" if width == 390 else "/about.html")).status == 200
        with page.expect_navigation(wait_until="domcontentloaded") as navigation:
            page.get_by_role("navigation", name="Guides").locator(f'a[href="{route_url}"]').press("Enter")
        response = navigation.value
        assert response and response.status == 200
        page.wait_for_url(origin + route_url)
        expect(page.locator("html")).to_have_attribute("lang", locale)
        if release:
            assert "noindex" not in response.headers.get("x-robots-tag", "").lower()
            expect(page.locator('meta[name="robots"][content*="noindex"]')).to_have_count(0)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + route_url)
            expect(page.locator('link[rel="alternate"][hreflang]')).to_have_count(2)
            for lang, paths in ROUTES.items():
                expect(page.locator(f'link[rel="alternate"][hreflang="{lang}"]')).to_have_attribute("href", ORIGIN + paths[0])
        else:
            expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
            expect(page.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)
        expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
        section = page.get_by_role("region", name=heading)
        expect(section.get_by_role("heading", level=3)).to_have_count(2)
        expect(section.get_by_role("heading", level=4)).to_have_count(4)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        if screens and width == 390:
            section.get_by_role("heading", level=2).focus()
            page.screenshot(path=screens / f"{locale}-station-preview.png")
        section.locator(f'a[href="{comparison}"]').press("Enter")
        page.wait_for_url(origin + comparison)
        backlink = page.locator(f'a[href="{route_url}#beach-stations"]')
        if release:
            expect(backlink).to_have_count(0)
            page.go_back()
        else:
            backlink.press("Enter")
            page.wait_for_url(origin + route_url + "#beach-stations")
            expect(page.locator("#beach-stations")).to_be_focused()
        section.locator(f'a[href="{planner}"]').press("Enter")
        page.wait_for_url(origin + planner)
        expect(page.locator("html")).to_have_attribute("lang", locale)
        page.go_back()
        opposite = "fr" if locale == "en" else "en"
        page.get_by_role("main").locator(f'a[lang="{opposite}"]').press("Enter")
        page.wait_for_url(origin + ROUTES[opposite][0])
        expect(page.locator("#beach-stations")).to_be_visible()
        page.go_back()
        cta = page.get_by_role("main").locator(".enquiry-cta a")
        expect(cta).to_have_attribute("href", enquiry)
        cta.press("Enter")
        page.wait_for_url(origin + enquiry)
        if use_js:
            form = page.locator(f'#enquiry-form [lang="{locale}"] form')
            expect(form).to_be_visible()
            assert all(value == "" for value in form.locator('input:not([type=hidden]), textarea')
                       .evaluate_all("fields => fields.map(field => field.value)"))
        else:
            expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
        assert all(method == "GET" and "/api/enquiry" not in url for method, url in requests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, nargs="?")
    parser.add_argument("--fallback", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--screens", type=Path)
    args = parser.parse_args()
    if bool(args.site) == args.live:
        parser.error("Supply a directory or --live")
    if args.screens:
        args.screens.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as play, (nullcontext(ORIGIN) if args.live else serve(args.site)) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for locale in ROUTES:
            for width in (320, 390, 1280):
                journey(browser, origin, width, locale, True, args.screens, args.release or args.live)
            journey(browser, origin, 320, locale, False, None, args.release or args.live)
        if args.fallback:
            check_fallback(browser, args.fallback)
        browser.close()
    print("Eight bilingual keyboard/browser journeys passed.")


def check_fallback(browser, site):
    with serve(site) as fallback, browser.new_context(java_script_enabled=False) as context:
        for locale, (url, _, planner, _, heading) in ROUTES.items():
            page = context.new_page()
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(fallback + "/")
                       and route.request.method == "GET" else route.abort())
            page.goto(fallback + url)
            section = page.get_by_role("region", name=heading)
            expect(section.get_by_role("heading", level=4)).to_have_count(0)
            expect(section.locator(f'a[href="{planner}"]')).to_be_visible()
    print("Two no-JS stale-evidence fallbacks passed.")


if __name__ == "__main__":
    main()
