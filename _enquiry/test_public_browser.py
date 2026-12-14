"""Exercise the actual publish directory over loopback with JS disabled."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from presentation import EMAIL, WHATSAPP


class QuietStaticHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def check_entry(browser, origin, entry, label, locale):
    with browser.new_context(viewport={'width': 320, 'height': 640},
                             java_script_enabled=False) as context:
        context.route('**/*', lambda route: route.continue_()
                      if route.request.url.startswith(origin + '/') else route.abort())
        page = context.new_page()
        page.goto(origin + entry)
        cta = page.get_by_role('link', name=label, exact=True)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for _ in range(60):
            page.keyboard.press('Tab')
            if cta.evaluate('link => link === document.activeElement'):
                break
        expect(cta).to_be_focused()
        assert cta.evaluate("""link => {
            const rect = link.getBoundingClientRect();
            const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
            return link.contains(hit) && getComputedStyle(link).outlineStyle !== 'none';
        }"""), f'Focused {locale} CTA is obscured on {entry}'

        page.keyboard.press('Enter')
        page.wait_for_url(f'{origin}/contact.html*#enquiry')
        destination = urlsplit(page.url)
        assert (destination.path, destination.query, destination.fragment) == (
            '/contact.html', 'lang=fr' if locale == 'fr' else '', 'enquiry')
        expect(page.locator('#enquiry')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        expect(page.locator('form')).to_have_count(0)
        links = [page.locator(f'#enquiry a[href="{href}"]') for href in (WHATSAPP, EMAIL)]
        for link in links:
            expect(link).to_be_visible()
        for _ in range(12):
            page.keyboard.press('Tab')
            if links[0].evaluate('link => link === document.activeElement'):
                break
        expect(links[0]).to_be_focused()
        page.keyboard.press('Tab')
        expect(links[1]).to_be_focused()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('public', type=Path)
    args = parser.parse_args()
    handler = partial(QuietStaticHandler, directory=args.public)
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        origin = f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as play:
                browser = play.chromium.launch(executable_path=shutil.which('chromium'))
                for entry in ('/', '/about.html'):
                    check_entry(browser, origin, entry, 'Enquire to book', 'en')
                    check_entry(browser, origin, entry, 'Demander un séjour', 'fr')
                request = browser.new_context().request
                for path in ('/_enquiry/app.py', '/_enquiry/test_release.py', '/.env',
                             '/docs/project-brain/MASTER-PLAN.md', '/.git/config', '/api/enquiry'):
                    assert request.get(origin + path).status == 404, path
                assert request.post(origin + '/contact.html').status == 501
                browser.close()
        finally:
            server.shutdown()
    print('Passed four 320px keyboard journeys without JS, contact fallback, and artifact HTTP boundaries.')


if __name__ == '__main__':
    main()
