"""Read both localized guides and their unchanged contact paths without submitting."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from localization_review import EQUIVALENTS


def check(root):
    count = 0
    with serve(root) as origin, sync_playwright() as play:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for width, js in ((320, False), (390, True), (1280, True)):
            with browser.new_context(viewport={"width": width, "height": 780}, java_script_enabled=js) as ctx:
                requests = []

                def guard(route):
                    req = route.request
                    requests.append((req.method, req.url))
                    if req.method == "GET" and req.url.startswith(origin + "/"):
                        route.continue_()
                    else:
                        route.abort()

                ctx.route("**/*", guard)
                page = ctx.new_page()
                for english, french in EQUIVALENTS:
                    paths = {"en": f"/guides/{english}.html", "fr": f"/fr/guides/{french}.html"}
                    for lang, path in paths.items():
                        assert page.goto(origin + "/about.html").status == 200
                        page.locator('a[href="/_localization-review.html"]').press("Enter")
                        page.wait_for_url(origin + "/_localization-review.html")
                        page.locator(f'a[href="{path}"]').press("Enter")
                        page.wait_for_url(origin + path)
                        page.wait_for_url(origin + path)
                        expect(page.locator("html")).to_have_attribute("lang", lang)
                        expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
                        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
                        other = "en" if lang == "fr" else "fr"
                        page.locator(f'main a[lang="{other}"][href="{paths[other]}"]').first.press("Enter")
                        page.wait_for_url(origin + paths[other])
                        expect(page.locator("html")).to_have_attribute("lang", other)
                        enquiry = "/contact.html" + ("?lang=fr" if other == "fr" else "") + "#enquiry"
                        page.locator(f'main a[href="{enquiry}"]').first.press("Enter")
                        page.wait_for_url(origin + enquiry)
                        if js:
                            expect(page.locator(f'#enquiry-form [lang="{other}"] form')).to_be_visible()
                        else:
                            expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
                        count += 1
                assert all(method == "GET" and "/api/enquiry" not in url for method, url in requests)
        browser.close()
    print(f"{count} GET-only journeys passed from About.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("preview", type=Path)
    check(cli.parse_args().preview)
