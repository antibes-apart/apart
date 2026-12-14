"""Apart Antibes enquiry preview. Run with python3 _enquiry/app.py."""
from collections import deque
from datetime import date, datetime
from hashlib import sha256
from hmac import compare_digest, digest
from html import escape
import mimetypes
from pathlib import Path
import re
import secrets
import time
from urllib.parse import parse_qs, urlencode
from wsgiref.simple_server import make_server, WSGIRequestHandler
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TTL = 1800
COPY = {
    'en': {
        'title': 'Enquire about a stay', 'switch': 'Français',
        'intro': 'Tell the host your preferred dates. An enquiry does not check availability or reserve the apartment.',
        'preview': 'Local test inbox only. Use a fictional address at example.invalid and fictional details.',
        'arrival': 'Arrival date', 'departure': 'Departure date', 'guests': 'Number of guests (1–99)',
        'email': 'Reply email', 'note': 'Note (optional, up to 500 characters)', 'submit': 'Send test enquiry',
        'success': 'Test enquiry received in the local inbox. No reservation has been made.',
        'invalid': 'Check the highlighted fields.', 'arrival_error': 'Choose today or later.',
        'departure_error': 'Choose a date after arrival.', 'guests_error': 'Enter a whole number from 1 to 99.',
        'email_error': 'Use a fictional address ending in @example.invalid.', 'note_error': 'Use up to 500 characters.',
        'retry': 'Delivery failed. Your details are below. Try again or use the contact links.',
        'expired': 'This form has expired or changed. Review your details before sending again.',
        'limit': 'Too many attempts. Wait one minute before trying again.',
    },
    'fr': {
        'title': 'Demander un séjour', 'switch': 'English',
        'intro': 'Indiquez vos dates souhaitées. Cette demande ne vérifie pas les disponibilités et ne réserve pas l’appartement.',
        'preview': 'Boîte de test locale. Utilisez une adresse fictive en @example.invalid et des informations fictives.',
        'arrival': 'Date d’arrivée', 'departure': 'Date de départ', 'guests': 'Nombre de personnes (1 à 99)',
        'email': 'E-mail de réponse', 'note': 'Message (facultatif, 500 caractères maximum)', 'submit': 'Envoyer la demande de test',
        'success': 'Demande de test reçue dans la boîte locale. Aucune réservation effectuée.',
        'invalid': 'Vérifiez les champs signalés.', 'arrival_error': 'Choisissez aujourd’hui ou une date ultérieure.',
        'departure_error': 'Choisissez une date après l’arrivée.', 'guests_error': 'Saisissez un entier de 1 à 99.',
        'email_error': 'Utilisez une adresse fictive se terminant par @example.invalid.', 'note_error': 'Limitez votre message à 500 caractères.',
        'retry': 'Échec de l’envoi. Vos informations figurent ci-dessous. Réessayez ou contactez l’hôte directement.',
        'expired': 'Le formulaire a expiré ou a changé. Vérifiez vos informations avant un nouvel envoi.',
        'limit': 'Trop de tentatives. Patientez une minute avant de réessayer.',
    },
}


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
    if not re.fullmatch(r'[1-9][0-9]?', values['guests']):
        errors.add('guests')
    if not re.fullmatch(r'[a-zA-Z0-9_+%-]+(?:\.[a-zA-Z0-9_+%-]+)*@example\.invalid', values['email']) or len(values['email'].split('@')[0]) > 64:
        errors.add('email')
    if len(values['note']) > 500:
        errors.add('note')
    return errors


def render(lang, token, values=None, errors=(), message=''):
    c = COPY[lang]
    other = 'fr' if lang == 'en' else 'en'
    values = values or {}
    parts = [f'<div lang="{lang}"><h2>{c["title"]}</h2>',
             f'<a lang="{other}" hreflang="{other}" href="?lang={other}#enquiry">{c["switch"]}</a>',
             f'<p>{c["intro"]}</p><p>{c["preview"]}</p>']
    if message:
        role = 'status' if message == 'success' else 'alert'
        parts.append(f'<p role="{role}" tabindex="-1" autofocus><strong>{c[message]}</strong></p>')
    if message != 'success':
        parts.extend([f'<form method="post" action="/contact.html?lang={lang}#enquiry">',
                      f'<input type="hidden" name="token" value="{token}">',
                      '<label class="trap" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>'])
        for name, attrs in [('arrival', f'type="date" min="{today()}"'), ('departure', 'type="date"'),
                            ('guests', 'type="number" min="1" max="99"'), ('email', 'type="email" autocomplete="off"'),
                            ('note', '')]:
            value = escape(values.get(name, ''), quote=True)
            error = ''
            if name in errors:
                attrs += f' aria-invalid="true" aria-describedby="{name}-error"'
                error = f'<span id="{name}-error">{c[name + "_error"]}</span>'
            control = (f'<textarea name="note" maxlength="500" {attrs}>{value}</textarea>' if name == 'note'
                       else f'<input name="{name}" {attrs} required value="{value}">')
            parts.append(f'<label>{c[name]}{control}</label>{error}')
        parts.append(f'<button>{c["submit"]}</button></form>')
    parts.append('</div>')
    return (ROOT / 'contact.html').read_text().replace('<!-- enquiry-form -->', ''.join(parts))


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
        values = {k: fields.get(k, [''])[0].strip() for k in ('arrival', 'departure', 'guests', 'email', 'note')}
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
        if path == '/contact.html' and method in ('GET', 'POST', 'HEAD'):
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
            allowed = (name in {'index.html', 'about.html', 'robots.txt', 'sitemap.xml'} or
                       re.fullmatch(r'(?:images|styles|scripts)/[\w.-]+', name))
            if allowed and file.is_file():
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
