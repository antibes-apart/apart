"""Open the review tools from the homepage or About using a GET-only browser."""
import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from build_tools import ORIGIN, PATHS
from browser_checks import serve

RUN_DATE = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


def key_click(page, locator):
    locator.focus()
    assert locator.evaluate("""el => {
        const box = el.getBoundingClientRect();
        return el.matches(':focus-visible') &&
            el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
    }""")
    page.keyboard.press("Enter")


def ax_node(cdp, selector):
    dom = cdp.send("DOM.getDocument")["root"]["nodeId"]
    node = cdp.send("DOM.querySelector", {"nodeId": dom, "selector": selector})["nodeId"]
    return cdp.send("Accessibility.getPartialAXTree", {"nodeId": node, "fetchRelatives": False})["nodes"][0]


def metadata(page, kind, locale, release):
    if release:
        expect(page.locator('meta[name="robots"][content*="noindex"]')).to_have_count(0)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href", ORIGIN + PATHS[locale][kind])
        expect(page.locator('link[rel="alternate"][hreflang]')).to_have_count(2)
        for lang in PATHS:
            expect(page.locator(f'link[rel="alternate"][hreflang="{lang}"]')).to_have_attribute(
                "href", ORIGIN + PATHS[lang][kind])
    else:
        expect(page.locator('meta[name="robots"]')).to_have_attribute("content", "noindex,follow")
        expect(page.locator('link[rel="canonical"], link[hreflang]')).to_have_count(0)


def check_tool_requests(origin, urls):
    allowed_paths = {entry for routes in PATHS.values() for entry in routes.values()} | {
        "/tools/holiday-tools.js", "/tools/holiday-tools.css", "/tools/model.js",
        "/images/facebook.png", "/images/whatsapp.png", "/styles/menu.css", "/styles/style.css",
        "/styles/contact-shortcuts.css", "/favicon.ico", "/images/favicon.png"
    }
    for url in urls:
        path = urlsplit(url).path
        assert url.startswith(origin + "/"), url
        assert path in allowed_paths or re.fullmatch(r"/scripts/menu\.[a-f0-9]+\.js", path), path


def journey(browser, origin, kind, locale, width, js, screenshots, release):
    with browser.new_context(viewport={"width": width, "height": 760}, java_script_enabled=js,
                             is_mobile=width < 500, has_touch=width < 500, service_workers="block",
                             timezone_id="America/Los_Angeles") as context:
        blocked, requests = [], []
        def allowed(route):
            request = route.request
            requests.append(request)
            if request.url.startswith(origin + "/") and request.method == "GET":
                route.continue_()
            else:
                blocked.append(request.method)
                route.abort()
        context.route("**/*", allowed)
        page = context.new_page()
        page.set_default_timeout(10_000)
        page.clock.set_fixed_time(RUN_DATE)
        start = "/" if width == 390 else "/about.html"
        assert page.goto(origin + start).status == 200
        path = PATHS[locale][kind]
        link = page.get_by_role("navigation", name="Travel tools").locator(f'a[href="{path}"]')
        with page.expect_navigation(wait_until="load") as navigation:
            link.press("Enter")
        response = navigation.value
        assert response is not None and response.status == 200
        if release:
            assert "noindex" not in response.headers.get("x-robots-tag", "").lower()
        page.wait_for_url(origin + path)
        expect(page.locator("html")).to_have_attribute("lang", locale)
        metadata(page, kind, locale, release)
        check_tool_requests(origin, page.evaluate("performance.getEntriesByType('resource').map(entry => entry.name)"))
        navigation_requests = len(requests)
        expect(page.get_by_role("heading", level=1)).to_have_count(1)
        assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
        keyboard = page.keyboard
        # The scroll region and skip link are the first two tab stops.
        keyboard.press("Tab")
        expect(page.locator(".contact-dock-page")).to_be_focused()
        keyboard.press("Tab")
        expect(page.locator(".tool-skip")).to_be_focused()
        keyboard.press("Enter")
        expect(page.locator("#tool-content")).to_be_focused()
        output = page.locator("#result")
        page.evaluate("history.replaceState(null, '', location.pathname)")
        if js:
            cdp = context.new_cdp_session(page)
            if kind == "plan":
                expect(page.locator("#starter li[id]")).to_have_count(3)
                key_click(page, page.locator("#customize-jump a"))
                expect(page.locator("#controls")).to_be_focused()
                keyboard.press("Tab")
                expect(page.locator("#days")).to_be_focused()
                assert ax_node(cdp, "#days")["role"]["value"] == "combobox"
                assert ax_node(cdp, "#first-day")["description"]["value"]
                page.locator("#first-day").fill("1999-12-31")
                key_click(page, page.locator("#calculate"))
                expect(page.locator("#first-day")).to_be_focused()
                assert ax_node(cdp, "#first-day")["description"]["value"].endswith(
                    page.locator("#first-day-error").inner_text())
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
                props = ax_node(cdp, "#lodging")
                assert props["role"]["value"] == "textbox"
                assert props["name"]["value"] == ("Hébergement" if locale == "fr" else "Accommodation")
                assert props["description"]["value"].endswith(page.locator("#lodging-error").inner_text())
                live = {item["name"]: item["value"]["value"] for item in ax_node(cdp, "#tool-status")["properties"]}
                assert live["live"] == "polite"
                for key, value in (("lodging", "175,50"), ("transport", "24.50"), ("activities", "0"),
                                   ("meals", "50"), ("extras", "0")):
                    page.locator("#" + key).fill(value)
                page.locator("#calculate").press("Enter")
                expect(output.locator("dd").last).to_contain_text(re.compile(r"250[,.]00"))
            expect(page.locator("#result-title")).to_be_focused()
            heading = ax_node(cdp, "#result-title")
            assert heading["role"]["value"] == "heading"
            assert heading["name"]["value"] == ("Votre résultat" if locale == "fr" else "Your result")
            assert page.url == origin + path or page.url == origin + path + "#controls"
            page.evaluate("() => { window.printCalls = 0; window.print = () => window.printCalls++; }")
            key_click(page, page.locator("#print"))
            page.wait_for_function("window.printCalls === 1")
            assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 0")
            page.emulate_media(media="print")
            expect(output).to_be_visible()
            expect(page.locator("#controls")).to_be_hidden()
            for selector in (".tool-links", ".contact-dock", "#print"):
                expect(page.locator(selector)).to_be_hidden()
            pdf_path = (screenshots / f"{kind}-{locale}.pdf") if screenshots and width == 390 else None
            assert page.pdf(path=pdf_path, tagged=True).startswith(b"%PDF")
            page.emulate_media(media="screen")
            if screenshots and width == 390:
                output.scroll_into_view_if_needed()
                page.screenshot(path=screenshots / f"{kind}-{locale}-390.png")
        else:
            expect(page.locator("#tool-fallback")).to_be_visible()
            expect(page.locator("#controls")).to_be_hidden()
            if kind == "plan":
                expect(page.locator("#starter li[id]")).to_have_count(3)
            else:
                expect(page.locator("#lodging")).to_be_disabled()
            page.emulate_media(media="print")
            expect(page.locator("#starter" if kind == "plan" else ".costs")).to_be_visible()
            assert page.pdf(tagged=True).startswith(b"%PDF")
            page.emulate_media(media="screen")
        opposite = "fr" if locale == "en" else "en"
        page.locator(f'.tool-nav a[lang="{opposite}"]').press("Enter")
        page.wait_for_url(origin + PATHS[opposite][kind])
        expect(page.locator("html")).to_have_attribute("lang", opposite)
        page.go_back()
        page.wait_for_url(re.compile(re.escape(origin + path) + r"(?:#controls)?$"))
        check_tool_requests(origin, (request.url for request in requests[navigation_requests:]))
        enquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
        cta = page.locator(".tool-links").locator(f'a[href="{enquiry}"]')
        key_click(page, cta)
        page.wait_for_url(origin + enquiry)
        if js:
            form = page.locator(f'#enquiry-form [lang="{locale}"] form')
            expect(form).to_be_visible()
            assert all(value == "" for value in form.locator('input:not([type=hidden]), textarea').evaluate_all(
                "fields => fields.map(field => field.value)"))
        else:
            expect(page.locator('#enquiry a[href^="mailto:"]')).to_be_visible()
        assert all(method == "GET" for method in blocked)
        assert not any(request.post_data or "/api/enquiry" in request.url for request in requests)
        contact = next(request for request in requests if request.url.startswith(origin + "/contact.html"))
        assert "referer" not in contact.all_headers()


def stale_and_query(browser, origin, release):
    page = browser.new_page()
    page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
               and route.request.method == "GET" else route.abort())
    page.clock.set_fixed_time(RUN_DATE)
    page.goto(origin + PATHS["en"]["plan"])
    page.locator("#calculate").press("Enter")
    expect(page.locator("#result")).to_be_visible()
    page.clock.set_fixed_time(datetime(2027, 4, 14, 1, tzinfo=timezone.utc))
    page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
    expect(page.locator("#result")).to_be_hidden()
    expect(page.locator("#starter")).to_be_hidden()
    page.goto(origin + PATHS["en"]["plan"] + "?days=3&firstDay=2027-04-14")
    expect(page.locator("#starter")).to_be_hidden()
    expect(page.locator("#controls")).to_be_hidden()
    expect(page.locator("#tool-status")).to_contain_text("evidence refresh")
    page.goto(origin + PATHS["en"]["budget"] + "?lodging=175")
    expect(page.locator("#lodging")).to_have_value("")
    metadata(page, "budget", "en", release)
    page.close()


def constrained_network(browser, origin, site):
    # Loopback under a cold 400 kbps profile. Budget the entire uncompressed tool payload.
    for locale, paths in PATHS.items():
        for kind, path in paths.items():
            with browser.new_context(viewport={"width": 320, "height": 760},
                                     service_workers="block") as context:
                page = context.new_page()
                page.clock.set_fixed_time(RUN_DATE)
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(origin + "/") else route.abort())
                page.goto(origin + "/about.html")
                cdp = context.new_cdp_session(page)
                cdp.send("Network.enable")
                cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                cdp.send("Network.emulateNetworkConditions", {
                    "offline": False, "latency": 400, "downloadThroughput": 50_000, "uploadThroughput": 25_000
                })
                requests = []
                page.on("request", lambda req: requests.append(req))
                if locale == "fr":
                    page.route("**/tools/holiday-tools.js", lambda route: route.abort())
                page.get_by_role("navigation", name="Travel tools").locator(f'a[href="{path}"]').press("Enter")
                page.wait_for_url(origin + path, wait_until="load")
                expect(page.get_by_role("heading", level=1)).to_be_visible()
                if locale == "fr":
                    expect(page.locator("#tool-fallback")).to_be_visible()
                    expect(page.locator("#controls")).to_be_hidden()
                    expect(page.locator("#starter" if kind == "plan" else ".costs")).to_be_visible()
                else:
                    expect(page.locator("#controls")).to_be_visible()
                    page.locator("#calculate").press("Enter")
                    expect(page.locator("#result")).to_be_visible()
                assert all(req.method == "GET" and req.url.startswith(origin + "/") for req in requests)
                assets = {req.url.removeprefix(origin + "/").split("?", 1)[0] for req in requests}
                assert len(assets) <= 12, assets
                size = sum((site / asset).stat().st_size for asset in assets)
                assert size <= 48 * 1024, (kind, locale, size)
                print(f"{kind} {locale} cold load: {len(assets)} local files, {size} uncompressed bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, nargs="?")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if bool(args.site) == args.live:
        parser.error("Supply a directory or --live")
    release = args.release or args.live
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as play, (nullcontext(ORIGIN) if args.live else serve(args.site)) as origin:
        browser = play.chromium.launch(executable_path=shutil.which("chromium"))
        for kind in ("plan", "budget"):
            for locale in ("en", "fr"):
                for width in (320, 390, 1280):
                    for js in (True, False):
                        journey(browser, origin, kind, locale, width, js, args.screenshots, release)
        stale_and_query(browser, origin, release)
        if args.site:
            constrained_network(browser, origin, args.site)
        browser.close()
    print("24 keyboard and browser journeys passed, with accessibility-tree and tagged print checks.")
    print("Expired-source and query isolation checks passed.")
    if args.site:
        print("Four constrained loads and module-loss fallback checks passed.")


if __name__ == "__main__":
    main()
