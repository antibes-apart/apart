"""Shared bilingual enquiry presentation for static pages and the local form."""
from html import escape

from site_contract import ROOT

CONTACT_ROUTE = '/contact.html'
ENQUIRY_ANCHOR = 'enquiry'
FORM_SLOT = '<!-- enquiry-form -->'
EMAIL = 'mailto:antibescharmingapartment@gmail.com'
WHATSAPP = 'https://wa.me/33627335434'
LOCALES = ('en', 'fr')

# Each variant identifies the surrounding page context and supplies tariff guidance.
TARIFF_NOTES = {
    'home': ('Ask the host about the rate for your dates.',
             'Demandez à l’hôte le tarif applicable à vos dates.'),
    'guide': ('See seasonal rates and ask about your dates.',
              'Consultez les tarifs saisonniers et renseignez-vous sur vos dates.'),
    'itinerary': ('Ask about rates for the dates in your itinerary.',
                  'Renseignez-vous sur les tarifs pour les dates de votre itinéraire.'),
    'calculator': ('Confirm the apartment rate with the host for your dates.',
                   'Confirmez auprès de l’hôte le tarif pour vos dates.'),
}
CTA_LABELS = ('Enquire to book', 'Demander un séjour')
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


# Each control shares its field name with server-side validation.
FIELDS = ('arrival', 'departure', 'guests', 'email', 'note')


def enquiry_url(locale, *, for_post=False):
    if locale not in LOCALES:
        raise ValueError(f'Unsupported enquiry locale: {locale}')
    query = f'?lang={locale}' if for_post or locale == 'fr' else ''
    return f'{CONTACT_ROUTE}{query}#{ENQUIRY_ANCHOR}'


def render_cta(surface):
    """Render bilingual links with a static contact destination for each locale."""
    if surface not in TARIFF_NOTES:
        raise ValueError(f'Unsupported enquiry surface: {surface}')
    lines = [f'<div class="enquiry-cta" data-enquiry-surface="{surface}">']
    for locale, label, note in zip(LOCALES, CTA_LABELS, TARIFF_NOTES[surface], strict=True):
        lines.append(f'    <p lang="{locale}"><a href="{enquiry_url(locale)}">'
                     f'{escape(label)}</a> · {escape(note)}</p>')
    lines.append('</div>')
    return '\n'.join(lines)


def render_fallback_links():
    return (
        f'<a href="{WHATSAPP}" target="_blank" rel="noopener noreferrer">'
        '📱 Message on WhatsApp / <span lang="fr">Écrire sur WhatsApp</span></a>\n'
        f'<a href="{EMAIL}">📧 Send an Email / <span lang="fr">Envoyer un e-mail</span></a>'
    )


def render_form(lang, token, minimum_date, values=None, errors=(), message=''):
    c = COPY[lang]
    other = 'fr' if lang == 'en' else 'en'
    values = values or {}
    parts = [f'<div lang="{lang}"><h2>{c["title"]}</h2>',
             f'<a lang="{other}" hreflang="{other}" href="{enquiry_url(other)}">{c["switch"]}</a>',
             f'<p>{c["intro"]}</p><p>{c["preview"]}</p>']
    if message:
        role = 'status' if message == 'success' else 'alert'
        parts.append(f'<p role="{role}" tabindex="-1" autofocus><strong>{c[message]}</strong></p>')
    if message != 'success':
        parts.extend([f'<form method="post" action="{enquiry_url(lang, for_post=True)}">',
                      f'<input type="hidden" name="token" value="{escape(token, quote=True)}">',
                      '<label class="trap" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>'])
        attributes = {
            'arrival': f'type="date" min="{minimum_date}"',
            'departure': 'type="date"',
            'guests': 'type="number" min="1" max="99"',
            'email': 'type="email" autocomplete="off"',
            'note': '',
        }
        for name in FIELDS:
            attrs = attributes[name]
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
    return ''.join(parts)


def contact_page(form):
    template = (ROOT / CONTACT_ROUTE.lstrip('/')).read_text(encoding='utf-8')
    if template.count(FORM_SLOT) != 1:
        raise ValueError('Contact template must have one enquiry form slot')
    return template.replace(FORM_SLOT, form)
