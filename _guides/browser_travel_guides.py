"""Exercise the three travel-guide cohorts from the existing About entry point."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import expect, sync_playwright

from browser_guide_discovery import guide_link

from browser_checks import serve
from build import ORIGIN, site_manifest
from travel_guides import RELATED


def visit(context, origin, key, guide, locale, state):
    page = context.new_page()
    path = guide["locales"][locale]["route"]
    assert page.goto(origin + "/about.html", wait_until="domcontentloaded").status == 200
    link = guide_link(page, path)
    with page.expect_navigation(wait_until="domcontentloaded") as navigation:
        link.press("Enter")
    assert navigation.value.status == 200
    expect(page.locator("html")).to_have_attribute("lang", locale)
    expect(page.locator("h1")).to_have_count(1)
    assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
    expect(page.locator(".contact-dock")).to_be_visible()
    if state == "preview":
        expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
        expect(page.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)
    else:
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + path)
        expect(page.locator('meta[name="robots"][content*="noindex"]')).to_have_count(0)
        expect(page.locator('link[rel="alternate"][hreflang]')).to_have_count(2)
        for lang, alt in guide["locales"].items():
            expect(page.locator(f'link[hreflang="{lang}"]')).to_have_attribute("href", ORIGIN + alt["route"])
    if state == "stale":
        expect(page.locator("main time")).to_have_count(0)
        if guide["cohort"] == "M":
            assert "1991–2020" in page.locator("main").inner_text()
    else:
        assert page.locator("main time").count()
    other = "fr" if locale == "en" else "en"
    translation = guide["locales"][other]["route"]
    page.locator(f'main a[lang="{other}"]').press("Enter")
    page.wait_for_url(origin + translation)
    expect(page.locator("html")).to_have_attribute("lang", other)
    page.go_back(wait_until="domcontentloaded")
    target = RELATED["rail" if guide["cohort"] == "N" else "itinerary"][locale][0]
    # This historic matrix checks the original related link; AA-N01 exercises the stay module separately.
    legacy_link = page.locator(f'main a[href="{target}"]:not(.stay-planning a, .transport-resolution a, .beach-planning a, .destination-planning a)')
    expect(legacy_link).to_have_count(1)
    legacy_link.press("Enter")
    page.wait_for_url(origin + target)
    expect(page.locator("html")).to_have_attribute("lang", locale)
    page.go_back(wait_until="domcontentloaded")

    enquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
    cta = page.locator("main .enquiry-cta a")
    expect(cta).to_have_attribute("href", enquiry)
    cta.focus()
    # Normalize back-navigation scroll restoration before measuring the hit area.
    # Keep both the keyboard focus-visible and topmost centre-hit requirements.
    cta.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'})")
    expect(cta).to_be_focused()
    assert cta.evaluate("""el => {
        const r = el.getBoundingClientRect()
        const hit = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2)
        return el.matches(':focus-visible') && el.contains(hit)
    }"""), (key, locale, state, page.viewport_size)
    cta.press("Enter")
    page.wait_for_url(origin + enquiry)
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("fresh", type=Path)
    parser.add_argument("stale", type=Path)
    args = parser.parse_args()
    guides = site_manifest()["travel_guides"]["guides"]
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for state, widths in (("preview", (320, 390, 1280)), ("fresh", (320, 390, 1280)), ("stale", (320, 1280))):
            count = 0
            with serve(getattr(args, state)) as origin:
                for width in widths:
                    use_js = width != 320
                    with browser.new_context(viewport={"width": width, "height": 780}, java_script_enabled=use_js,
                                             is_mobile=width < 500, has_touch=width < 500, service_workers="block") as ctx:
                        requests = []

                        def get_only(route):
                            req = route.request
                            requests.append((req.method, req.url))
                            if req.method == "GET" and req.url.startswith(origin + "/"):
                                route.continue_()
                            else:
                                route.abort()

                        ctx.route("**/*", get_only)
                        for key, guide in guides.items():
                            for lang in guide["locales"]:
                                page = visit(ctx, origin, key, guide, lang, state)
                                if use_js:
                                    form = page.locator(f'#enquiry-form [lang="{lang}"] form')
                                    expect(form).to_be_visible()
                                    assert all(value == "" for value in form.locator('input:not([type="hidden"]), textarea')
                                               .evaluate_all("fields => fields.map(field => field.value)"))
                                else:
                                    expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
                                page.close()
                                count += 1
                        assert all(method == "GET" and "/api/enquiry" not in url for method, url in requests)
            print(f"{count} {state} journeys passed from About. No inquiry was sent.", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
