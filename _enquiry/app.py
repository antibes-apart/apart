"""Apart Antibes enquiry preview. Run with python3 _enquiry/app.py."""
from collections import deque
from datetime import date, datetime
from hashlib import sha256
from hmac import compare_digest, digest
import mimetypes
import re
import secrets
import time
from unicodedata import category
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server, WSGIRequestHandler
from zoneinfo import ZoneInfo

from presentation import CONTACT_ROUTE, FIELDS, MAX_GUESTS, MAX_NAME_LENGTH, contact_page, render_form
from site_contract import PUBLIC_FILES, ROOT

TTL = 1800


def today():
    return datetime.now(ZoneInfo('Europe/Paris')).date()


def validate(values):
    errors = set()
    dates = {}
    for field in ('arrival', 'departure'):
        try:
            parsed = date.fromisoformat(values[field])
            if parsed.isoformat() != values[field]:
                raise ValueError
            dates[field] = parsed
        except ValueError:
            errors.add(field)
    if dates.get('arrival', date.max) < today():
        errors.add('arrival')
    if 'arrival' in dates and dates.get('departure', date.max) <= dates['arrival']:
        errors.add('departure')
    if not re.fullmatch(rf'[1-{MAX_GUESTS}]', values['guests']):
        errors.add('guests')
    name = values['full_name']
    name_without_joiners = name.replace('\u200c', '').replace('\u200d', '')
    if not name_without_joiners.strip() or len(name.encode('utf-16-le')) // 2 > MAX_NAME_LENGTH or any(
        category(char) in {'Cc', 'Cf', 'Cs', 'Zl', 'Zp'} and char not in '\u200c\u200d' for char in name
    ):
        errors.add('full_name')
    if not re.fullmatch(r'[a-zA-Z0-9_+%-]+(?:\.[a-zA-Z0-9_+%-]+)*@example\.invalid', values['email']) or len(values['email'].split('@')[0]) > 64:
        errors.add('email')
    if len(values['note']) > 500:
        errors.add('note')
    return errors


def render(lang, token, values=None, errors=(), message=''):
    return contact_page(render_form(lang, token, today(), values, errors, message))


class TestInbox:
    """Accept simulations locally. Discard the body immediately."""
    def __init__(self):
        self.count = 0

    def deliver(self, values):
        self.count += 1
        return True


class Preview:
    def __init__(self, inbox=None):
        self.inbox = inbox or TestInbox()
        self.key = secrets.token_bytes(32)
        self.receipts = {}
        self.attempts = deque()

    def token(self):
        body = f'{int(time.time())}.{secrets.token_hex(16)}'
        return body + '.' + digest(self.key, body.encode(), 'sha256').hex()

    def valid_token(self, token):
        if not re.fullmatch(r'[0-9]{10}\.[a-f0-9]{32}\.[a-f0-9]{64}', token):
            return False
        body, signature = token.rsplit('.', 1)
        return (0 <= time.time() - int(body.split('.')[0]) < TTL and
                compare_digest(signature, digest(self.key, body.encode(), 'sha256').hex()))

    def submit(self, env, lang):
        now = time.time()
        self.receipts = {k: v for k, v in self.receipts.items() if v[0] > now}
        while self.attempts and self.attempts[0] <= now - 60:
            self.attempts.popleft()
        if len(self.attempts) >= 30:
            return '429 Too Many Requests', render(lang, self.token(), message='limit')
        self.attempts.append(now)
        if env.get('CONTENT_TYPE', '').split(';')[0] != 'application/x-www-form-urlencoded':
            return '415 Unsupported Media Type', ''
        try:
            size = int(env.get('CONTENT_LENGTH') or 0)
            if not 0 < size <= 10000:
                return '413 Payload Too Large', ''
            fields = parse_qs(env['wsgi.input'].read(size).decode(), keep_blank_values=True, max_num_fields=8)
            if any(len(v) != 1 for v in fields.values()):
                raise ValueError
        except (UnicodeError, ValueError):
            return '400 Bad Request', ''
        token = fields.get('token', [''])[0]
        values = {k: fields.get(k, [''])[0] for k in FIELDS}
        values = {k: value if k == 'full_name' else value.strip() for k, value in values.items()}
        if fields.get('website', [''])[0]:
            return '400 Bad Request', ''
        if not self.valid_token(token):
            return '409 Conflict', render(lang, self.token(), values, message='expired')
        errors = validate(values)
        if errors:
            return '422 Unprocessable Entity', render(lang, token, values, errors, 'invalid')
        fingerprint = digest(self.key, urlencode(values).encode(), sha256)
        if token in self.receipts:
            if fingerprint != self.receipts[token][1]:
                return '409 Conflict', render(lang, self.token(), values, message='expired')
        else:
            try:
                accepted = self.inbox.deliver(values)
            except OSError:
                accepted = False
            if not accepted:
                return '503 Service Unavailable', render(lang, token, values, message='retry')
            self.receipts[token] = (int(token.split('.')[0]) + TTL, fingerprint)
        return '200 OK', render(lang, '', message='success')

    def __call__(self, env, start):
        path = env['PATH_INFO']
        method = env['REQUEST_METHOD']
        status = '200 OK'
        mime = 'text/html; charset=utf-8'
        if path == CONTACT_ROUTE and method in ('GET', 'POST', 'HEAD'):
            lang = 'fr' if parse_qs(env['QUERY_STRING']).get('lang') == ['fr'] else 'en'
            if method == 'POST':
                status, body = self.submit(env, lang)
            else:
                body = render(lang, self.token())
            body = body.encode()
        elif method not in ('GET', 'HEAD'):
            status, body = '405 Method Not Allowed', b''
        else:
            name = path.strip('/') or 'index.html'
            file = ROOT / name
            if name in PUBLIC_FILES and file.is_file():
                mime = mimetypes.guess_type(name)[0] or 'application/octet-stream'
                body = file.read_bytes()
            else:
                status, body = '404 Not Found', b''
        start(status, [('Content-Type', mime), ('Cache-Control', 'no-store'),
                       ('Referrer-Policy', 'no-referrer'), ('X-Robots-Tag', 'noindex'),
                       ('Content-Length', str(len(body)))])
        return [b'' if method == 'HEAD' else body]


class PrivateLog(WSGIRequestHandler):
    def log_request(self, code='-', size='-'):
        print(f'preview response {code}', flush=True)


if __name__ == '__main__':
    with make_server('127.0.0.1', 3000, Preview(), handler_class=PrivateLog) as server:
        server.serve_forever()
