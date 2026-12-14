"""Open the review tools from the homepage or About using a GET-only browser."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil

from playwright.sync_api import expect, sync_playwright

from build_tools import PATHS
from browser_checks import serve

RUN_DATE = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


def journey(browser, origin, kind, locale, width, js, screenshots):
    with browser.new_context(viewport={"width": width, "height": 760}, java_script_enabled=js,
                             is_mobile=width < 500, has_touch=width < 500, service_workers="block",
                             timezone_id="America/Los_Angeles") as context:
        blocked = []
        def allowed(route):
            request = route.request
            if request.url.startswith(origin + "/") and request.method == "GET":
                route.continue_()
            else:
                blocked.append(request.method)
                route.abort()
        context.route("**/*", allowed)
        page = context.new_page()
        page.clock.set_fixed_time(RUN_DATE)
        start = "/" if width == 390 else "/about.html"
        assert page.goto(origin + start).status == 200
        path = PATHS[locale][kind]
        link = page.get_by_role("navigation", name="Travel tools").locator(f'a[href="{path}"]')
        link.press("Enter")
        page.wait_for_url(origin + path)
        expect(page.locator("html")).to_have_attribute("lang", locale)
        expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
        expect(page.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)
        expect(page.get_by_role("heading", level=1)).to_have_count(1)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        output = page.locator("#result")
        if js:
            if kind == "plan":
                expect(page.locator("#starter li[id]")).to_have_count(3)
                page.select_option("#days", "3")
                page.select_option("#pace", "varied")
                page.select_option("#party", "family")
                page.locator("#first-day").fill("2027-03-27")
                page.locator("#calculate").press("Enter")
                expect(output.locator("section")).to_have_count(3)
                expect(output).to_contain_text("Cannes")
                expect(output.locator("h3").last).to_contain_text("29")
                expect(output).to_contain_text("poussette" if locale == "fr" else "toilets")
                page.select_option("#pace", "gentle")
                expect(output).to_be_hidden()
                page.locator("#calculate").press("Enter")
                expect(output).to_be_visible()
                expect(output).not_to_contain_text("Cannes")
            else:
                expect(page.locator("#lodging")).to_have_value("")
                page.locator("#calculate").press("Enter")
                expect(output.locator("dd").last).to_contain_text(
                    "Indisponible" if locale == "fr" else "Unavailable")
                page.locator("#lodging").fill("-1")
                page.locator("#calculate").press("Enter")
                expect(output).to_be_hidden()
                expect(page.locator("#lodging")).to_be_focused()
                expect(page.locator("#lodging-error")).to_be_visible()
                for key, value in (("lodging", "175,50"), ("transport", "24.50"), ("activities", "0"),
                                   ("meals", "50"), ("extras", "0")):
                    page.locator("#" + key).fill(value)
                page.locator("#calculate").press("Enter")
                expect(output.locator("dd").last).to_contain_text(re.compile(r"250[,.]00"))
            assert page.url == origin + path
            assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
            page.emulate_media(media="print")
            expect(output).to_be_visible()
            expect(page.locator("#controls")).to_be_hidden()
            assert page.pdf().startswith(b"%PDF")
            page.emulate_media(media="screen")
            if screenshots and width == 390:
                output.scroll_into_view_if_needed()
                page.screenshot(path=screenshots / f"{kind}-{locale}-390.png")
        else:
            expect(page.locator("#controls")).to_be_hidden()
            if kind == "plan":
                expect(page.locator("#starter li[id]")).to_have_count(3)
            else:
                expect(page.locator("#lodging")).to_be_disabled()
        opposite = "fr" if locale == "en" else "en"
        page.locator(f'.tool-nav a[lang="{opposite}"]').press("Enter")
        page.wait_for_url(origin + PATHS[opposite][kind])
        expect(page.locator("html")).to_have_attribute("lang", opposite)
        page.go_back()
        page.wait_for_url(origin + path)
        enquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
        cta = page.locator(".tool-links").locator(f'a[href="{enquiry}"]')
        cta.focus()
        assert cta.evaluate("""el => {
            const box = el.getBoundingClientRect();
            return el.matches(':focus-visible') &&
                el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
        }""")
        page.keyboard.press("Enter")
        page.wait_for_url(origin + enquiry)
        if js:
            expect(page.locator(f'#enquiry-form [lang="{locale}"] form')).to_be_visible()
        else:
            expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
        assert "POST" not in blocked


def stale_and_query(browser, origin):
    page = browser.new_page()
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
               and route.request.method == "GET" else route.abort())
    page.clock.set_fixed_time(datetime(2027, 4, 14, 1, tzinfo=timezone.utc))
    page.goto(origin + PATHS["en"]["plan"] + "?days=3&firstDay=2027-04-14")
    expect(page.locator("#starter")).to_be_hidden()
    expect(page.locator("#controls")).to_be_hidden()
    expect(page.locator("#tool-status")).to_contain_text("evidence refresh")
    page.goto(origin + PATHS["en"]["budget"] + "?lodging=175")
    expect(page.locator("#lodging")).to_have_value("")
    expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
    page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as play, serve(args.preview) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for kind in ("plan", "budget"):
            for locale in ("en", "fr"):
                for width in (320, 390, 1280):
                    for js in (True, False):
                        journey(browser, origin, kind, locale, width, js, args.screenshots)
        stale_and_query(browser, origin)
        browser.close()
    print("24 navigation journeys passed, plus checks for stale evidence and ignored query inputs.")


if __name__ == "__main__":
    main()
