"""Verify the generated static artifact, commerce variants and reporting fixture."""
from datetime import timedelta
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit
from xml.etree import ElementTree

from app import Preview, today
from build_public import build_public
from presentation import COPY, FIELDS, FORM_SLOT, enquiry_url, render_cta, render_form
from site_contract import CANONICAL_ROUTES, PUBLIC_FILES, ROOT

ORIGIN = 'https://www.apartantibes.com'


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, name):
        return [attrs for tag, attrs in self.tags if tag == name]


class ReleaseTests(unittest.TestCase):
    def test_renderer_variants_and_form_labels(self):
        for surface in ('home', 'guide', 'itinerary', 'calculator'):
            parser = Tags(render_cta(surface))
            self.assertEqual(parser.find('div')[0]['data-enquiry-surface'], surface)
            self.assertEqual([p['lang'] for p in parser.find('p')], ['en', 'fr'])
            self.assertEqual([a['href'] for a in parser.find('a')],
                             ['/contact.html#enquiry', '/contact.html?lang=fr#enquiry'])
        with self.assertRaises(ValueError):
            render_cta('unknown')
        with self.assertRaises(ValueError):
            enquiry_url('unknown')
        for locale in ('en', 'fr'):
            parser = Tags(render_form(locale, 'fictional-token', today()))
            self.assertEqual(parser.find('div')[0]['lang'], locale)
            self.assertEqual(parser.find('form'),
                             [{'method': 'post', 'action': f'/contact.html?lang={locale}#enquiry'}])
            self.assertEqual([node['name'] for node in parser.find('input')[2:] + parser.find('textarea')],
                             list(FIELDS))
            self.assertEqual(set(COPY[locale]), set(COPY['en']))

    def test_allowlisted_artifact_and_static_budgets(self):
        with TemporaryDirectory() as temp:
            output = Path(temp) / 'public'
            build_public(output)
            with self.assertRaises(FileExistsError):
                build_public(output)
            files = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
            self.assertEqual(files, set(PUBLIC_FILES))
            for name in files - {'contact.html'}:
                self.assertEqual((output / name).read_bytes(), (ROOT / name).read_bytes(), name)
            self.assertEqual((output / 'CNAME').read_text().strip(), urlsplit(ORIGIN).hostname)
            self.assertIn(f'Sitemap: {ORIGIN}/sitemap.xml', (output / 'robots.txt').read_text())
            sitemap = ElementTree.parse(output / 'sitemap.xml')
            self.assertEqual([node.text for node in sitemap.findall('.//{*}loc')],
                             [ORIGIN + path for path in CANONICAL_ROUTES])
            self.assertLess(sum((output / name).stat().st_size for name in files), 4_300_000)
            self.assertLess(sum((output / name).stat().st_size for name in files
                                if name.startswith(('styles/', 'scripts/'))), 9_000)

            for path, name in CANONICAL_ROUTES.items():
                with self.subTest(path=path):
                    html = (output / name).read_text(encoding='utf-8')
                    self.assertLess(len(html.encode()), 14_000 if path == '/' else 5_000)
                    parser = Tags(html)
                    canonicals = [a['href'] for a in parser.find('link') if a.get('rel') == 'canonical']
                    self.assertEqual(canonicals, [ORIGIN + path])
                    self.assertEqual(len(parser.find('h1')), 1)
                    self.assertEqual(len(parser.find('title')), 1)
                    self.assertEqual(sum(meta.get('name') == 'description' for meta in parser.find('meta')), 1)
                    ids = [attrs['id'] for _, attrs in parser.tags if 'id' in attrs]
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertFalse(parser.find('form'))
                    self.assertNotIn(FORM_SLOT, html)
                    self.assertNotIn('example.invalid', html)
                    self.assertTrue(all(attrs.get('alt') for attrs in parser.find('img')))
                    for tag, attr in [('script', 'src'), ('img', 'src'), ('link', 'href'), ('a', 'href')]:
                        for attrs in parser.find(tag):
                            url = urlsplit(attrs.get(attr, ''))
                            if not url.scheme and not url.netloc and url.path not in ('', '/'):
                                self.assertIn(url.path.lstrip('/'), files)
                    surfaces = [attrs['data-enquiry-surface'] for attrs in parser.find('div')
                                if 'data-enquiry-surface' in attrs]
                    self.assertEqual(surfaces, {'/': ['home'], '/about.html': ['guide']}.get(path, []))
                    if path == '/contact.html':
                        self.assertIn('enquiry', ids)
                        self.assertEqual({urlsplit(a['href']).scheme for a in parser.find('a')},
                                         {'', 'mailto', 'https'})
            style = (output / 'styles/style.css').read_text()
            for filename in re.findall(r"url\('\.\./([^']+)'\)", style):
                self.assertIn(filename, files)

    def test_synthetic_reporting_fixture(self):
        # Test-local counters exercise the proposed report definitions. No runtime hooks.
        app = Preview()
        fixture = {'period_start': '2030-01-07', 'cta_clicks': 2,
                   'accepted_enquiries': 1, 'confirmed_reservations': 0}
        report = {'period_start': fixture['period_start'], 'cta_clicks': 0,
                  'accepted_enquiries': 0, 'confirmed_reservations': 0}
        for _ in ('home', 'guide'):
            report['cta_clicks'] += 1
        token = app.token()

        def submit(guests):
            body = urlencode({
                'token': token, 'arrival': today(), 'departure': today() + timedelta(days=1),
                'guests': guests, 'full_name': 'Fictional Name', 'email': 'fixture@example.invalid',
            }).encode()
            status, _ = app.submit({
                'CONTENT_TYPE': 'application/x-www-form-urlencoded',
                'CONTENT_LENGTH': str(len(body)), 'wsgi.input': BytesIO(body),
            }, 'en')
            return int(status.split()[0])

        self.assertEqual(submit(0), 422)
        with patch.object(app.inbox, 'deliver', return_value=False):
            self.assertEqual(submit(2), 503)
        self.assertEqual(app.inbox.count, 0)
        self.assertEqual(submit(2), 200)
        self.assertEqual(submit(2), 200)
        report['accepted_enquiries'] = app.inbox.count
        self.assertEqual(report, fixture)
