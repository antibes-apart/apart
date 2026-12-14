from datetime import timedelta
from io import BytesIO
import re
import unittest
from urllib.parse import urlencode
from unittest.mock import patch

from app import Preview, today, TTL


class EnquiryTests(unittest.TestCase):
    def setUp(self):
        self.app = Preview()
        self.token = self.app.token()
        self.fields = dict(arrival=str(today()), departure=str(today()+timedelta(days=1)),
                           email='tester@example.invalid', guests='1', full_name='Zoë D’Arcy-Lee', note='', token=self.token)

    def submit(self, **changes):
        body = urlencode(self.fields | changes).encode()
        return self.app.submit(dict(CONTENT_TYPE='application/x-www-form-urlencoded',
                                    CONTENT_LENGTH=str(len(body)), **{'wsgi.input': BytesIO(body)}), 'en')

    def test_dates_and_limits(self):
        for change in [dict(arrival='2030-02-30'), dict(arrival=str(today()-timedelta(days=1))),
                       dict(departure=str(today())), dict(guests='0'), dict(guests='6'),
                       dict(guests='1.5'), dict(full_name='   '), dict(full_name='Fiction\nName'), dict(email='fiction@invalid.test'), dict(note='x'*501)]:
            with self.subTest(change=change):
                self.assertTrue(self.submit(**change)[0].startswith('422'))
        self.assertTrue(self.submit(guests='5', note='x'*500)[0].startswith('200'))

    def test_retry_and_replay(self):
        with patch.object(self.app.inbox, 'deliver', side_effect=OSError):
            status, page = self.submit()
            self.assertTrue(status.startswith('503'))
            self.assertIn(self.token, page)
            self.assertNotIn('Test enquiry received', page)
        for _ in range(2):
            status, page = self.submit()
            self.assertTrue(status.startswith('200'))
            self.assertIn('Test enquiry received', page)
            self.assertNotIn('tester@', page)
        self.assertTrue(self.submit(guests='2')[0].startswith('409'))
        self.assertEqual(self.app.inbox.count, 1)

    def test_abuse_and_expiration(self):
        self.assertTrue(self.submit(website='bot')[0].startswith('400'))
        self.assertTrue(self.submit(token='unknown')[0].startswith('409'))
        with patch('app.time.time', return_value=int(self.token.split('.')[0])+TTL):
            self.assertTrue(self.submit()[0].startswith('409'))
        for _ in range(31):
            status, _ = self.submit(website='bot')
        self.assertTrue(status.startswith('429'))
        self.assertEqual(self.app.inbox.count, 0)

    def test_escape_and_body_limit(self):
        _, page = self.submit(guests='0', note='<i>fiction</i>')
        self.assertIn('&lt;i&gt;fiction&lt;/i&gt;', page)
        self.assertTrue(self.submit(note='x'*12000)[0].startswith('413'))
