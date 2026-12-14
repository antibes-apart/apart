"""Browser regression checks for the static contact shortcuts. All network calls are stubbed."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


SITE = Path(__file__).resolve().parents[1]
WHATSAPP = 'https://wa.me/33627335434'
EMAIL = 'mailto:antibescharmingapartment@gmail.com'


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def serve(path):
    handler = partial(QuietHandler, directory=path)
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()


def routes(context, origin):
    requests = []

    def intercept(route):
        url = route.request.url
        if url == origin + '/api/enquiry':
            assert route.request.method == 'POST'
            requests.append(route.request.post_data_json)
            route.fulfill(status=422, json={'ok': False, 'code': 'invalid', 'fields': ['full_name']})
        elif url.startswith(origin + '/'):
            route.continue_()
        elif url.startswith(WHATSAPP):
            route.fulfill(status=200, content_type='text/html', body='<title>WhatsApp link test</title>')
        else:
            route.abort()

    context.route('**/*', intercept)
    return requests


def reachable(locator):
    assert locator.evaluate("""element => {
        const rect = element.getBoundingClientRect();
        const x = rect.x + rect.width / 2;
        const y = rect.y + rect.height / 2;
        return element.contains(document.elementFromPoint(x, y));
    }"""), locator


def check(browser, origin, entry, width, height, locale, screenshot_dir):
    with browser.new_context(viewport={'width': width, 'height': height},
                             is_mobile=width < 500, has_touch=width < 500) as context:
        requests = routes(context, origin)
        page = context.new_page()
        suffix = '?lang=fr' if locale == 'fr' else ''
        page.goto(origin + entry + suffix)
        assert page.locator('link[rel=canonical]').get_attribute('href') == (
            'https://www.apartantibes.com' + entry)
        dock = page.locator('.contact-shortcuts')
        enquiry = dock.get_by_role('link', name='Demander un séjour' if suffix else 'Enquire to Book', exact=True)
        whatsapp = dock.get_by_role('link', name='Écrire sur WhatsApp' if suffix else 'Message on WhatsApp', exact=True)
        consent = page.locator('#accept-cookies')
        expect(enquiry).to_have_attribute('href', f'/contact.html{suffix}#enquiry')
        expect(whatsapp).to_have_attribute('href', WHATSAPP)
        expect(whatsapp.locator('img')).to_have_js_property('naturalWidth', 72)
        expect(consent).to_be_visible()
        for action in (enquiry, whatsapp):
            rect = action.bounding_box()
            assert rect['width'] >= 44 and rect['height'] >= 44, rect
            reachable(action)
        initial = dock.bounding_box()
        area = page.locator('.contact-dock-page')
        assert area.evaluate('el => el.scrollWidth <= el.clientWidth')
        area.focus()
        page.keyboard.press('End')
        page.wait_for_function('''() => {
            const page = document.querySelector('.contact-dock-page');
            return page.scrollHeight - page.scrollTop - page.clientHeight <= 1;
        }''')
        assert area.evaluate('el => el.scrollTop > 0')
        assert dock.bounding_box() == initial
        footer = page.locator('footer').bounding_box()
        assert footer['y'] >= 0 and footer['y'] + footer['height'] <= initial['y'] + 1, (footer, initial)
        reachable(consent)
        if screenshot_dir:
            area.evaluate('el => el.scrollTop = 0')
            page.screenshot(path=screenshot_dir / f'after-{width}.png', animations='disabled')

        enquiry.focus()
        assert enquiry.evaluate("(el) => getComputedStyle(el).outlineStyle !== 'none'")
        page.keyboard.press('Tab')
        expect(whatsapp).to_be_focused()
        page.keyboard.press('Shift+Tab')
        expect(enquiry).to_be_focused()
        page.keyboard.press('Enter')
        page.wait_for_url(f'{origin}/contact.html{suffix}#enquiry')
        assert urlsplit(page.url).fragment == 'enquiry'
        expect(page.locator('#enquiry-form [lang="' + locale + '"]')).to_be_visible()
        assert page.locator('#enquiry').bounding_box()['y'] >= 0
        assert page.locator('#enquiry').bounding_box()['y'] < dock.bounding_box()['y']
        expect(page.locator(f'#enquiry a[href="{EMAIL}"]')).to_have_count(1)
        expect(page.locator(f'#enquiry a[href="{WHATSAPP}"]')).to_have_count(1)
        for name, value in {
            'arrival': '2030-01-01', 'departure': '2030-01-02', 'guests': '5',
            'full_name': 'Synthetic Review', 'email': 'visitor@example.com',
        }.items():
            field = page.locator(f'#enquiry-form [name="{name}"]')
            field.fill(value)
            reachable(field)
        button = page.locator('#enquiry-form form button')
        button.click()
        error = page.locator('#full_name-error')
        expect(error).to_be_visible()
        error.scroll_into_view_if_needed()
        reachable(error)
        assert len(requests) == 1
        reachable(consent)
        if screenshot_dir:
            page.screenshot(path=screenshot_dir / f'after-form-{width}.png', animations='disabled')
        consent.click()
        expect(page.locator('#cookie-banner')).to_be_hidden()
        reachable(enquiry)

        # Verify the external destination without contacting WhatsApp or opening a real chat.
        with page.expect_popup() as popup:
            whatsapp.click()
        expect(popup.value).to_have_title('WhatsApp link test')
        assert popup.value.url.rstrip('/') == WHATSAPP

        locale_link = page.locator('#enquiry-form a[hreflang]')
        locale_link.click()
        other_name = 'Enquire to Book' if suffix else 'Demander un séjour'
        expect(dock.get_by_role('link', name=other_name, exact=True)).to_be_visible()
        assert len(requests) == 1


def check_no_script(browser, origin):
    with browser.new_context(java_script_enabled=False, viewport={'width': 320, 'height': 640}) as context:
        routes(context, origin)
        page = context.new_page()
        page.goto(origin + '/')
        dock = page.locator('.contact-shortcuts')
        for name in ('Enquire to Book', 'Demander un séjour', 'Message on WhatsApp'):
            expect(dock.get_by_role('link', name=name, exact=True)).to_be_visible()
        expect(page.locator('#cookie-banner')).to_be_hidden()
        dock.get_by_role('link', name='Demander un séjour', exact=True).click()
        page.wait_for_url(f'{origin}/contact.html?lang=fr#enquiry')
        expect(page.locator(f'#enquiry a[href="{EMAIL}"]')).to_be_visible()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    viewports = [
        ('/', 320, 640, 'en'),
        ('/about.html', 390, 844, 'fr'),
        ('/about.html', 1280, 800, 'en'),
    ]
    with sync_playwright() as playwright, serve(SITE) as origin:
        browser = playwright.chromium.launch(executable_path=shutil.which('chromium'))
        if args.baseline and args.screenshots:
            with serve(args.baseline) as before:
                for entry, width, height, locale in viewports:
                    with browser.new_context(viewport={'width': width, 'height': height},
                                             is_mobile=width < 500, has_touch=width < 500) as context:
                        routes(context, before)
                        page = context.new_page()
                        page.goto(before + entry + ('?lang=fr' if locale == 'fr' else ''))
                        page.screenshot(path=args.screenshots / f'before-{width}.png', animations='disabled')
        for entry, width, height, locale in viewports:
            check(browser, origin, entry, width, height, locale, args.screenshots)
        check_no_script(browser, origin)
        browser.close()
    print('Passed Chromium at 320, 390 and 1280 px, EN/FR, no-JS, form recovery, consent and direct links.')


if __name__ == '__main__':
    main()
