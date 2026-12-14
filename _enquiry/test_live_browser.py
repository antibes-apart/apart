"""Run the opted-in production artifact in Chromium with synthetic API responses."""
from datetime import timedelta
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from app import today
from build_public import build_public
from presentation import EMAIL, WHATSAPP
from site_contract import PUBLIC_FILES
from test_public_browser import QuietStaticHandler


def check_form(browser, origin, locale, width):
    with browser.new_context(viewport={'width': width, 'height': 800}) as context:
        responses = [
            (422, {'ok': False, 'code': 'invalid', 'fields': ['departure', 'full_name']}),
            (503, {'ok': False, 'code': 'unavailable'}),
            (429, {'ok': False, 'code': 'limit'}),
            (200, {'ok': False}),
            (200, {'ok': True}),
        ]
        seen = []

        def route_request(route):
            url = route.request.url
            if url == origin + '/api/enquiry':
                assert route.request.method == 'POST'
                assert route.request.headers['content-type'] == 'application/json'
                assert route.request.headers['origin'] == origin
                seen.append(route.request.post_data_json)
                status, payload = responses[len(seen) - 1]
                route.fulfill(status=status, json=payload)
            elif url.startswith(origin + '/'):
                route.continue_()
            else:
                route.abort()

        context.route('**/*', route_request)
        page = context.new_page()
        page.goto(origin + f'/contact.html?lang={locale}#enquiry')
        form = page.locator('#enquiry-form form')
        expect(form).to_be_visible()
        # The existing consent banner can be dismissed without making an external request.
        page.locator('#accept-cookies').click()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        is_french = locale == 'fr'
        departure = form.locator('[name=departure]')
        guest_label = 'Nombre de personnes (indicatif, 1–5)' if is_french else 'Number of guests (estimated, 1–5)'
        guests = form.get_by_role('spinbutton', name=guest_label, exact=True)
        expect(guests).to_have_attribute('min', '1')
        expect(guests).to_have_attribute('max', '5')
        name = form.get_by_label('Nom et prénom' if is_french else 'Full name', exact=True)
        expect(name).to_have_attribute('maxlength', '100')
        expect(name).to_have_attribute('autocomplete', 'name')
        expect(page.locator('#enquiry-form')).to_contain_text(
            'vos nom et prénom' if is_french else 'full name')
        expect(page.locator('#enquiry-form')).to_contain_text(
            'ne réserve pas' if is_french else 'does not check availability, make a booking or take payment')
        for field, value in {'arrival': str(today()), 'departure': str(today()),
                             'email': 'visitor@example.com', 'note': 'Synthetic'}.items():
            form.locator(f'[name={field}]').fill(value)
        status = page.locator('#enquiry-form [role=status]')
        button = form.get_by_role('button')
        guests.fill('5')
        button.press('Enter')
        assert name.evaluate('input => input.validity.valueMissing')
        assert not seen
        name.fill('Synthetic\u202eName')
        guests.fill('6')
        button.press('Enter')
        assert guests.evaluate('input => input.validity.rangeOverflow')
        assert not seen
        count = '5' if is_french else '1'
        guests.fill(count)
        button.press('Enter')
        expect(departure).to_have_attribute('aria-invalid', 'true')
        expect(departure).to_have_attribute('aria-describedby', 'departure-error')
        expect(name).to_have_attribute('aria-invalid', 'true')
        expect(name).to_have_attribute('aria-describedby', 'full_name-error')
        full_name = 'Maya D’Arcy-López 李'
        name.fill(full_name)
        expect(name).not_to_have_attribute('aria-invalid', 'true')
        departure.fill(str(today() + timedelta(days=2)))
        expect(departure).not_to_have_attribute('aria-invalid', 'true')

        button.press('Enter')
        expect(status).to_contain_text('pas pu confirmer' if locale == 'fr' else 'couldn’t confirm')
        expect(form.locator('[name=email]')).to_have_value('visitor@example.com')
        expect(name).to_have_value(full_name)
        for href in (EMAIL, WHATSAPP):
            expect(page.locator(f'#enquiry a[href="{href}"]')).to_be_visible()

        button.press('Enter')
        expect(status).to_contain_text('une minute' if locale == 'fr' else 'one minute')
        button.press('Enter')
        expect(status).to_contain_text('pas pu confirmer' if locale == 'fr' else 'couldn’t confirm')
        button.press('Enter')
        expect(status).to_contain_text('envoyée pour remise' if locale == 'fr' else 'sent for delivery')
        expect(form).to_be_hidden()
        assert 'visitor' not in page.url
        assert [payload['locale'] for payload in seen] == [locale] * 5
        assert seen[-1] == {
            'locale': locale, 'arrival': str(today()), 'departure': str(today() + timedelta(days=2)),
            'guests': count, 'full_name': full_name, 'email': 'visitor@example.com', 'note': 'Synthetic', 'website': '',
        }


def main():
    with TemporaryDirectory() as temp:
        public = Path(temp) / 'public'
        build_public(public, enable_enquiry=True)
        assert {p.relative_to(public).as_posix() for p in public.rglob('*') if p.is_file()} == (
            set(PUBLIC_FILES) | {'scripts/enquiry.js'})
        contact = (public / 'contact.html').read_text()
        assert 'example.invalid' not in contact and 'Test enquiry' not in contact
        handler = partial(QuietStaticHandler, directory=public)
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            origin = f'http://127.0.0.1:{server.server_port}'
            try:
                with sync_playwright() as play:
                    browser = play.chromium.launch(executable_path=shutil.which('chromium'))
                    check_form(browser, origin, 'en', 1280)
                    check_form(browser, origin, 'fr', 320)
                    with browser.new_context(java_script_enabled=False) as context:
                        context.route('**/*', lambda route: route.continue_()
                                      if route.request.url.startswith(origin + '/') else route.abort())
                        page = context.new_page()
                        page.goto(origin + '/contact.html?lang=fr#enquiry')
                        expect(page.locator('form')).to_have_count(0)
                        for href in (EMAIL, WHATSAPP):
                            expect(page.locator(f'#enquiry a[href="{href}"]')).to_be_visible()
                    browser.close()
            finally:
                server.shutdown()
    print('Passed EN desktop, FR 320px, failure recovery, and no-JS fallback on the opt-in artifact.')


if __name__ == '__main__':
    main()
