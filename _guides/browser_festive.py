"""Replay the festive site from About, with external requests and submissions blocked."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from build import ORIGIN, site_manifest
from festive import families
import winter


def explore(browser, origin, family, all_families, locale, width, use_js, candidate, stale=False, winter_group=None):
    with browser.new_context(viewport={"width": width, "height": 760}, java_script_enabled=use_js,
                             is_mobile=width < 500, has_touch=width < 500, service_workers="block") as context:
        requests = []

        def get_only(route):
            req = route.request
            requests.append((req.method, req.url))
            if req.method == "GET" and req.url.startswith(origin + "/"):
                route.continue_()
            else:
                route.abort()

        context.route("**/*", get_only)
        page = context.new_page()
        assert page.goto(origin + "/about.html").status == 200
        hub = all_families[0]["locales"][locale]["route"]
        page.get_by_role("navigation", name="Guides").locator(f'a[href="{hub}"]').press("Enter")
        page.wait_for_url(origin + hub)
        if winter_group:
            fragment = "winter-" + winter_group
            page.get_by_role("main").locator(f'nav a[href="#{fragment}"]').press("Enter")
            page.wait_for_url(origin + hub + "#" + fragment)
            expect(page.locator(f"#{fragment}")).to_be_focused()
        path = family["locales"][locale]["route"]
        if path != hub:
            with page.expect_navigation(wait_until="domcontentloaded") as navigation:
                page.get_by_role("main").locator(f'a[href="{path}"]').press("Enter")
            assert navigation.value.status == 200
        page.wait_for_url(origin + path if path != hub or not winter_group else origin + hub + "#" + fragment)
        expect(page.locator("html")).to_have_attribute("lang", locale)
        expect(page.get_by_role("heading", level=1)).to_have_count(1)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        if candidate:
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + path)
            expect(page.locator('meta[name="robots"][content*="noindex"]')).to_have_count(0)
            expect(page.locator('link[rel="alternate"][hreflang]')).to_have_count(2)
            for lang, alt in family["locales"].items():
                expect(page.locator(f'link[hreflang="{lang}"]')).to_have_attribute("href", ORIGIN + alt["route"])
        else:
            expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
            expect(page.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)

        if stale:
            expect(page.locator('time[datetime]:not([datetime="2026-12-15"])')).to_have_count(0)
            label = "Dates à revérifier" if locale == "fr" else "Dates need to be rechecked"
            assert page.get_by_role("main").get_by_text(label).count() > 0

        opposite = "fr" if locale == "en" else "en"
        page.get_by_role("main").locator(f'a[lang="{opposite}"]').press("Enter")
        page.wait_for_url(origin + family["locales"][opposite]["route"])
        expect(page.locator("html")).to_have_attribute("lang", opposite)
        page.go_back()

        planner = "/fr/outils/itineraire.html" if locale == "fr" else "/tools/itinerary.html"
        page.get_by_role("main").locator(f'a[href="{planner}"]').press("Enter")
        page.wait_for_url(origin + planner)
        expect(page.locator("html")).to_have_attribute("lang", locale)
        page.go_back()
        enquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
        cta = page.get_by_role("main").locator(".enquiry-cta a")
        expect(cta).to_have_attribute("href", enquiry)
        cta.focus()
        assert cta.evaluate("""el => {
            const r = el.getBoundingClientRect();
            return el.matches(':focus-visible') && el.contains(document.elementFromPoint(
                r.left + r.width / 2, r.top + r.height / 2));
        }""")
        page.keyboard.press("Enter")
        page.wait_for_url(origin + enquiry)
        if use_js:
            form = page.locator(f'#enquiry-form [lang="{locale}"] form')
            expect(form).to_be_visible()
            assert all(value == "" for value in form.locator('input:not([type="hidden"]), textarea')
                       .evaluate_all("fields => fields.map(field => field.value)"))
        else:
            expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
        assert all(method == "GET" and "/api/enquiry" not in url for method, url in requests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--stale", type=Path)
    parser.add_argument("--screens", type=Path)
    parser.add_argument("--winter", action="store_true")
    args = parser.parse_args()
    manifest = site_manifest()
    groups = {}
    if args.winter:
        raw = manifest["winter"]
        guides = winter.families(raw)
        assert guides[0]["id"] == raw["landing"]
        groups = {row["id"]: row["category"] for row in raw["events"]}
    else:
        guides = families(manifest["festive"])
    with sync_playwright() as play, serve(args.preview) as pre, serve(args.candidate) as release:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for guide in guides:
            for locale in ("en", "fr"):
                for width, js in ((320, False), (390, True), (1280, True)):
                    explore(browser, pre, guide, guides, locale, width, js, False, winter_group=groups.get(guide["id"]))
                    explore(browser, release, guide, guides, locale, width, js, True, winter_group=groups.get(guide["id"]))
        if args.stale:
            with serve(args.stale) as stale:
                for guide in guides:
                    for locale in ("en", "fr"):
                        explore(browser, stale, guide, guides, locale, 320, False, True, stale=True, winter_group=groups.get(guide["id"]))
        if args.screens:
            args.screens.mkdir(parents=True, exist_ok=True)
            page = browser.new_page(viewport={"width": 390, "height": 800}, java_script_enabled=False)
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(pre + "/")
                       and route.request.method == "GET" else route.abort())
            for guide in (guides[0], guides[1]):
                for locale in ("en", "fr"):
                    page.goto(pre + guide["locales"][locale]["route"])
                    page.screenshot(path=args.screens / f'{guide["id"]}-{locale}.png')
        browser.close()
    print("30 preview and 30 release journeys passed from About. No enquiry was sent.")
    if args.stale:
        print("10 stale fallback journeys passed with JavaScript disabled.")


if __name__ == "__main__":
    main()
