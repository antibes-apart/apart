"""Exercise the three no-car guide families via their preview About links."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from build import site_manifest


def journey(browser, origin, family, locale, width, use_js, screenshots):
    with browser.new_context(viewport={"width": width, "height": 750}, java_script_enabled=use_js,
                             is_mobile=width < 500, has_touch=width < 500) as context:
        context.route("**/*", lambda route: route.continue_()
                      if route.request.url.startswith(origin + "/") and route.request.method == "GET"
                      else route.abort())
        site = context.new_page()
        landing = site.goto(origin + "/about.html")
        assert landing and landing.status == 200
        entry = family["locales"][locale]
        link = site.get_by_role("navigation", name="Guides").get_by_role("link", name=entry["title"], exact=True)
        link.focus()
        site.keyboard.press("Enter")
        site.wait_for_url(origin + entry["route"])
        expect(site.locator("html")).to_have_attribute("lang", locale)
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
    parser.add_argument("preview", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    families = [family for family in site_manifest()["families"] if family["template"] == "route-guide"]
    with sync_playwright() as play, serve(args.preview) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for family in families:
            for locale in ("en", "fr"):
                for width in (320, 390, 1280):
                    journey(browser, origin, family, locale, width, True, args.screenshots)
                journey(browser, origin, family, locale, 320, False, None)
        browser.close()
    print("24 FR/EN browser journeys passed via About, locale switch and keyboard enquiry links, including six no-JS fallbacks.")


if __name__ == "__main__":
    main()
