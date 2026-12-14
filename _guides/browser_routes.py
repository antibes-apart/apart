"""Exercise the no-car guides through static or live site navigation."""
import argparse
from contextlib import nullcontext
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from build import ORIGIN, site_manifest


def journey(browser, origin, family, locale, width, use_js, screenshots, release):
    with browser.new_context(viewport={"width": width, "height": 750}, java_script_enabled=use_js,
                             is_mobile=width < 500, has_touch=width < 500, service_workers="block") as context:
        context.route("**/*", lambda route: route.continue_()
                      if route.request.url.startswith(origin + "/") and route.request.method == "GET"
                      else route.abort())
        site = context.new_page()
        entry_page = "/" if release and width == 390 else "/about.html"
        landing = site.goto(origin + entry_page)
        assert landing and landing.status == 200
        entry = family["locales"][locale]
        link = site.get_by_role("navigation", name="Guides").get_by_role("link", name=entry["title"], exact=True)
        link.focus()
        with site.expect_navigation(wait_until="domcontentloaded") as navigation:
            site.keyboard.press("Enter")
        response = navigation.value
        assert response and response.status == 200
        site.wait_for_url(origin + entry["route"])
        expect(site.locator("html")).to_have_attribute("lang", locale)
        if release:
            assert "noindex" not in response.headers.get("x-robots-tag", "").lower()
            expect(site.locator('meta[name="robots"][content*="noindex"]')).to_have_count(0)
            expect(site.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + entry["route"])
            expect(site.locator('link[rel="alternate"][hreflang]')).to_have_count(2)
            for lang, page in family["locales"].items():
                expect(site.locator(f'link[rel="alternate"][hreflang="{lang}"]')).to_have_attribute(
                    "href", ORIGIN + page["route"])
        else:
            expect(site.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
            expect(site.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)
        main = site.get_by_role("main")
        expect(main.get_by_role("heading", level=1)).to_have_count(1)
        expect(main.get_by_role("heading", level=3)).to_have_count(len(family["records"]))
        assert site.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        if screenshots and width == 390 and use_js:
            site.screenshot(path=screenshots / f'{family["id"]}-{locale}.png')
        other_locale = "fr" if locale == "en" else "en"
        alternate = main.get_by_role("link", name="Français" if locale == "en" else "English", exact=True)
        alternate.press("Enter")
        site.wait_for_url(origin + family["locales"][other_locale]["route"])
        expect(site.locator("html")).to_have_attribute("lang", other_locale)
        site.go_back()
        site.wait_for_url(origin + entry["route"])
        cta = main.locator(".enquiry-cta a")
        expected = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
        expect(cta).to_have_attribute("href", expected)
        cta.focus()
        assert cta.evaluate("""el => {
            const r = el.getBoundingClientRect();
            return el.matches(':focus-visible') && el.contains(document.elementFromPoint(
                r.left + r.width / 2, r.top + r.height / 2));
        }""")
        site.keyboard.press("Enter")
        site.wait_for_url(origin + expected)
        if use_js:
            expect(site.locator(f'#enquiry-form [lang="{locale}"] form')).to_be_visible()
        else:
            expect(site.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
            expect(site.locator('#enquiry a[href^="https://wa.me/"]')).to_be_visible()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", nargs="?", type=Path)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if bool(args.site) == args.live:
        parser.error("Supply a local site directory or --live")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    families = [family for family in site_manifest()["families"] if family["template"] == "route-guide"]
    with sync_playwright() as play, (nullcontext(ORIGIN) if args.live else serve(args.site)) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for family in families:
            for locale in ("en", "fr"):
                for width in (320, 390, 1280):
                    journey(browser, origin, family, locale, width, True, args.screenshots, args.release or args.live)
                journey(browser, origin, family, locale, 320, False, None, args.release or args.live)
        browser.close()
    print("24 FR/EN browser journeys passed via site navigation, locale switch and keyboard enquiry links, including six no-JS fallbacks.")


if __name__ == "__main__":
    main()
