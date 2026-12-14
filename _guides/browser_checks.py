"""Exercise the static noindex preview over loopback with external requests blocked."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def copyfile(self, source, destination):
        try:
            super().copyfile(source, destination)
        except (BrokenPipeError, ConnectionResetError):
            # Navigation can cancel a preceding page's local asset.
            pass


@contextmanager
def serve(directory):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=directory)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()


def check(browser, origin, width, locale, use_js, screenshots, release):
    with browser.new_context(viewport={"width": width, "height": 750}, java_script_enabled=use_js,
                             is_mobile=width < 500, has_touch=width < 500) as context:
        context.route("**/*", lambda route: route.continue_()
                      if route.request.url.startswith(origin + "/") and route.request.method == "GET"
                      else route.abort())
        page = context.new_page()
        page.goto(origin + "/about.html")
        discover = page.get_by_role("navigation", name="Guides")
        link = discover.get_by_role("link", name="Plages publiques en famille à Antibes et Juan-les-Pins"
                                   if locale == "fr" else "Public beaches in Antibes and Juan-les-Pins for families")
        link.focus()
        page.keyboard.press("Enter")
        expect(page.locator("html")).to_have_attribute("lang", locale)
        expect(page.get_by_role("heading", level=1)).to_have_count(1)
        if release:
            live = "https://www.apartantibes.com"
            expected = {"en": "/guides/antibes-public-beach-facilities.html",
                        "fr": "/fr/guides/plages-publiques-antibes-equipements.html"}
            expect(page.locator('meta[name="robots"][content*="noindex"]')).to_have_count(0)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", live + expected[locale])
            expect(page.locator('link[rel="alternate"][hreflang]')).to_have_count(2)
            for lang, path in expected.items():
                expect(page.locator(f'link[rel="alternate"][hreflang="{lang}"]')).to_have_attribute("href", live + path)
        else:
            expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
            expect(page.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)
        main = page.get_by_role("main")
        expect(main.locator(".comparison-cards > li")).to_have_count(18)
        expect(main.get_by_role("heading", name="PLAGE DU PONTEIL", exact=True)).to_have_count(1)
        expect(main.get_by_role("heading", name="PLAGE DE LA SALIS 2", exact=True)).to_have_count(1)
        expect(main.get_by_role("link", name="Antibes (7)", exact=True)).to_have_count(1)
        garoupe = main.get_by_role("listitem").filter(has=page.get_by_role(
            "heading", name="PLAGE DE LA GAROUPE", exact=True))
        expect(garoupe).to_contain_text("Cap d’Antibes")
        jump = main.get_by_role("link", name="Juan-les-Pins (11)", exact=True)
        jump.press("Enter")
        page.wait_for_url("**#comparison-group-2")
        expect(main.get_by_role("heading", name="Juan-les-Pins", exact=True)).to_be_focused()
        page.locator(".contact-dock-page").evaluate("el => el.scrollTop = 0")
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        call_to_action = page.get_by_role("main").locator(".enquiry-cta a")
        suffix = "?lang=fr" if locale == "fr" else ""
        expect(call_to_action).to_have_attribute("href", f"/contact.html{suffix}#enquiry")
        active = page.url.split("#", 1)[0]
        other = page.get_by_role("main").get_by_role("link", name="English" if suffix else "Français", exact=True)
        other.press("Enter")
        expect(page.locator("html")).to_have_attribute("lang", "en" if suffix else "fr")
        page.goto(active)
        if screenshots:
            page.screenshot(path=screenshots / f"guide-{locale}-{width}.png")
        call_to_action.focus()
        assert call_to_action.evaluate("""el => {
            const r = el.getBoundingClientRect();
            return el.matches(':focus-visible') && el.contains(document.elementFromPoint(
                r.left + r.width / 2, r.top + r.height / 2));
        }""")
        page.keyboard.press("Enter")
        page.wait_for_url(f"{origin}/contact.html{suffix}#enquiry")
        if use_js:
            expect(page.locator(f'#enquiry-form [lang="{locale}"] form')).to_be_visible()
        else:
            expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
            expect(page.locator('#enquiry a[href^="https://wa.me/"]')).to_be_visible()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as play, serve(args.preview) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (320, 390, 1280):
            for locale in ("en", "fr"):
                check(browser, origin, width, locale, True, args.screenshots, args.release)
        for locale in ("en", "fr"):
            check(browser, origin, 320, locale, False, None, args.release)
        browser.close()
    print("Eight beach comparator journeys passed: EN/FR, keyboard sector navigation, three widths, enquiry and no-JS fallbacks.")


if __name__ == "__main__":
    main()
