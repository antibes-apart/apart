"""Read-only keyboard paths from Home's localized planning starter."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_checks import serve
from verify_home_planning import CHOICES, ORIGIN


def evaluate(browser, directory):
    with serve(directory) as origin:
        for width, js in ((320, False), (390, True), (1280, True)):
            with browser.new_context(viewport={"width": width, "height": 780},
                                     java_script_enabled=js, is_mobile=width < 500,
                                     has_touch=width < 500, service_workers="block") as context:
                context.route("**/*", lambda route: route.continue_()
                              if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                              and "/api/enquiry" not in route.request.url else route.abort())
                for locale, destinations in CHOICES.items():
                    page = context.new_page()
                    inquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
                    assert page.goto(origin + "/").status == 200
                    start = page.locator("#stay-planning")
                    expect(start.locator("summary")).to_have_count(2)
                    expect(start.locator("details[open]")).to_have_count(0)
                    assert page.locator(".enquiry-cta[data-enquiry-surface=home] "
                                        f'a[href="{inquiry}"]').get_attribute("href") == inquiry
                    for href in destinations:
                        group = start.locator(f'details[lang="{locale}"]')
                        title = group.locator("summary")
                        expect(title).to_be_visible()
                        assert title.bounding_box()["height"] >= 44
                        title.press("Enter")
                        expect(group).to_have_attribute("open", "")
                        assert group.evaluate("el => el.scrollWidth <= el.clientWidth")
                        assert page.evaluate("document.documentElement.scrollWidth <= "
                                             "document.documentElement.clientWidth")
                        link = group.locator(f'a[href="{href}"]')
                        expect(link).to_be_visible()
                        link.press("Enter")
                        page.wait_for_url(origin + href)
                        if "#" in href:
                            heading = page.locator("#guides-" + locale)
                            expect(heading).to_be_visible()
                            expect(heading.locator("..")).to_have_attribute("lang", locale)
                        else:
                            expect(page.locator("html")).to_have_attribute("lang", locale)
                            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + href)
                        assert page.goto(origin + "/").status == 200
                    page.locator(".enquiry-cta[data-enquiry-surface=home] "
                                 f'a[href="{inquiry}"]').press("Enter")
                    page.wait_for_url(origin + inquiry)
                    if js:
                        expect(page.locator(f'#enquiry-form [lang="{locale}"] form')).to_be_visible()
                    else:
                        expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
                    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        evaluate(browser, args.site)
        browser.close()
    print("24 localized Home starter-link journeys and six enquiry-entry journeys passed; no submission.")
