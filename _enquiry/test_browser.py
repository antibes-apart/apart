"""Run from repository root with Playwright for Python and Chromium installed."""
from datetime import timedelta
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree
import shutil
from unittest.mock import patch
from wsgiref.simple_server import make_server

from playwright.sync_api import sync_playwright, expect
from app import Preview, PrivateLog, ROOT, today

app = Preview()
server = make_server('127.0.0.1', 0, app, handler_class=PrivateLog)
Thread(target=server.serve_forever, daemon=True).start()
origin = f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as play:
    browser = play.chromium.launch(executable_path=shutil.which('chromium'))
    for width, js, french, entry in [(1280, True, False, '/'), (320, False, True, '/about.html'),
                                     (320, True, False, '/')]:
        context = browser.new_context(viewport={'width': width, 'height': 800}, java_script_enabled=js)
        context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
        page = context.new_page()
        page.goto(origin+entry)
        cta = page.get_by_role('link', name='Demander un séjour' if french else 'Enquire to book', exact=True)
        cta.focus()
        page.keyboard.press('Enter')
        form = page.locator('form')
        expect(form).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        expect(page.locator('#direct ~ a[href^="mailto:"]')).to_be_visible()
        expect(page.locator('#direct ~ a[href^="https://wa.me/"]')).to_be_visible()
        email = form.get_by_label('E-mail de réponse' if french else 'Reply email')
        note = form.locator('textarea')
        arrival = form.locator('[name=arrival]')
        arrival.focus()
        page.keyboard.press('Tab')
        # Chromium dates have several editable segments. Verify logical order at the last fields.
        email.focus()
        page.keyboard.press('Tab')
        expect(note).to_be_focused()
        page.keyboard.press('Tab')
        expect(form.get_by_role('button')).to_be_focused()
        arrival.fill(str(today()))
        form.locator('[name=departure]').fill(str(today()))
        form.get_by_role('spinbutton').fill('2')
        form.locator('[name=full_name]').fill('Zoë D’Arcy-Lee')
        email.fill('fiction@example.invalid')
        form.get_by_role('button').press('Enter')
        expect(page.locator('[name=departure]')).to_have_attribute('aria-invalid','true')
        page.locator('[name=departure]').fill(str(today()+timedelta(days=2)))
        if french:
            with patch.object(app.inbox, 'deliver', return_value=False):
                form.get_by_role('button').press('Enter')
                expect(page.get_by_role('alert')).to_contain_text('Échec')
                expect(email).to_have_value('fiction@example.invalid')
            expect(page.locator('#direct ~ a[href^="mailto:"]')).to_be_visible()
        form.get_by_role('button').press('Enter')
        expect(page.get_by_role('status')).to_contain_text('Demande de test reçue' if french else 'Test enquiry received')
        assert 'fiction' not in page.url and not page.locator('form').count()
        context.close()
    assert app.inbox.count == 3
    page = browser.new_page()
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    paths = ['/','/about.html','/contact.html']
    sitemap = ElementTree.fromstring(page.request.get(origin+'/sitemap.xml').body())
    assert [urlsplit(e.text).path for e in sitemap.findall('.//{*}loc')] == paths
    titles = set()
    for path in paths + ['/index.html']:
        page.goto(origin+path)
        expected = '/' if path == '/index.html' else path
        expect(page.locator('[rel=canonical]')).to_have_attribute('href','https://www.apartantibes.com'+expected)
        expect(page.get_by_role('link',name='Home',exact=True)).to_have_attribute('href','/')
        titles.add(page.title())
    assert len(titles) == 3
    for path in ['/docs/project-brain/MASTER-PLAN.md','/_enquiry/app.py','/.git/config']:
        assert page.request.get(origin+path).status == 404
    context = browser.new_context(java_script_enabled=False, viewport={'width': 320, 'height': 640})
    static = context.new_page()
    static.route('**/*', lambda route: route.abort() if route.request.url.startswith('https:') else route.continue_())
    static.route(origin+'/contact.html', lambda route: route.fulfill(path=ROOT/'contact.html', content_type='text/html'))
    static.goto(origin+'/contact.html#enquiry')
    expect(static.get_by_role('link', name='Home', exact=True)).to_be_visible()
    expect(static.locator('a[href^="mailto:"]')).to_be_visible()
    expect(static.locator('a[href^="https://wa.me/"]')).to_be_visible()
    assert static.locator('form').count() == 0
    context.close()
    browser.close()
server.shutdown()
print('Passed 3 keyboard enquiry journeys, mobile/no-JS fallbacks, canonical and exposure checks.')
