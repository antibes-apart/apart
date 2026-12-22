"""Native keyboard guide discovery, using no JavaScript and no inquiry submission."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright


def guide_link(page, path):
    """Return a visible link, opening any native About disclosure with Enter."""
    nav = page.get_by_role("navigation", name="Guides", exact=True)
    link = nav.locator(f'a[href="{path}"]')
    disclosure = nav.locator("details").filter(has=page.locator(f'a[href="{path}"]'))
    if disclosure.count() and disclosure.get_attribute("open") is None:
        summary = disclosure.locator("summary")
        summary.press("Enter")
        expect(disclosure).to_have_attribute("open", "")
    return link


def evaluate(browser, directory):
    from browser_checks import serve
    from build import site_manifest
    from guide_discovery import group_register
    expected_pairs = len(group_register())
    with serve(directory) as origin:
        for width, js in ((320, False), (390, True), (1280, True)):
            with browser.new_context(viewport={"width": width, "height": 780},
                                     java_script_enabled=js, is_mobile=width < 500,
                                     has_touch=width < 500, service_workers="block") as context:
                context.route("**/*", lambda route: route.continue_()
                              if route.request.method == "GET" and route.request.url.startswith(origin + "/")
                              and "/api/enquiry" not in route.request.url else route.abort())
                for locale in ("en", "fr"):
                    page = context.new_page()
                    assert page.goto(origin + "/about.html").status == 200
                    nav = page.get_by_role("navigation", name="Guides", exact=True)
                    assert nav.locator('a[href^="/guides/"],a[href^="/fr/guides/"]').count() == 2 * expected_pairs
                    switch = nav.locator(f':scope > p a[href="#guides-{locale}"]')
                    switch.press("Enter")
                    page.wait_for_url(origin + "/about.html#guides-" + locale)
                    heading = nav.locator(f"#guides-{locale}")
                    expect(heading).to_be_focused()
                    section = nav.locator(f'section[lang="{locale}"]')
                    expect(section.locator("details")).to_have_count(6)
                    assert section.locator('a[href$=".html"]').count() == expected_pairs
                    assert nav.locator("details[open]").count() == 0
                    page.keyboard.press("Tab")
                    expect(section.locator(f'a[href="#guides-{"fr" if locale == "en" else "en"}"]')).to_be_focused()
                    page.keyboard.press("Tab")
                    expect(section.locator("summary").first).to_be_focused()
                    key = "maurice-rouvier-promenade"
                    path = site_manifest()["travel_release"]["routes"][key][locale]
                    link = guide_link(page, path)
                    expect(link).to_be_visible()
                    assert nav.evaluate("el => el.scrollWidth <= el.clientWidth")
                    link.press("Enter")
                    page.wait_for_url(origin + path)
                    expect(page.locator("html")).to_have_attribute("lang", locale)
                    inquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
                    page.locator("main .enquiry-cta a").press("Enter")
                    page.wait_for_url(origin + inquiry)
                    if js:
                        expect(page.locator(f'#enquiry-form [lang="{locale}"] form')).to_be_visible()
                    else:
                        expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
                    page.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        evaluate(browser, args.site)
        browser.close()
    print("Six bilingual keyboard discovery journeys passed at 320, 390 and 1280 px; no inquiry sent.")


if __name__ == "__main__":
    main()
