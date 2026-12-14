"""Shared bilingual enquiry presentation for static pages and the local form."""
from html import escape

from site_contract import ROOT

CONTACT_ROUTE = '/contact.html'
ENQUIRY_ANCHOR = 'enquiry'
FORM_SLOT = '<!-- enquiry-form -->'
EMAIL = 'mailto:antibescharmingapartment@gmail.com'
WHATSAPP = 'https://wa.me/33627335434'
LOCALES = ('en', 'fr')
MAX_GUESTS = 5
MAX_NAME_LENGTH = 100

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
        'arrival': 'Arrival date', 'departure': 'Departure date', 'guests': f'Number of guests (estimated, 1–{MAX_GUESTS})',
        'full_name': 'Full name',
        'email': 'Reply email', 'note': 'Note (optional, up to 500 characters)', 'submit': 'Send test enquiry',
        'success': 'Test enquiry received in the local inbox. No reservation has been made.',
        'invalid': 'Check the highlighted fields.', 'arrival_error': 'Choose today or later.',
        'departure_error': 'Choose a date after arrival.', 'guests_error': f'Enter a whole number from 1 to {MAX_GUESTS}.',
        'full_name_error': f'Enter your full name on one line, up to {MAX_NAME_LENGTH} characters, without control characters.',
        'email_error': 'Use a fictional address ending in @example.invalid.', 'note_error': 'Use up to 500 characters.',
        'retry': 'Delivery failed. Your details are below. Try again or use the contact links.',
        'expired': 'This form has expired or changed. Review your details before sending again.',
        'limit': 'Too many attempts. Wait one minute before trying again.',
    },
    'fr': {
        'title': 'Demander un séjour', 'switch': 'English',
        'intro': 'Indiquez vos dates souhaitées. Cette demande ne vérifie pas les disponibilités et ne réserve pas l’appartement.',
        'preview': 'Boîte de test locale. Utilisez une adresse fictive en @example.invalid et des informations fictives.',
        'arrival': 'Date d’arrivée', 'departure': 'Date de départ', 'guests': f'Nombre de personnes (indicatif, 1–{MAX_GUESTS})',
        'full_name': 'Nom et prénom',
        'email': 'E-mail de réponse', 'note': 'Message (facultatif, 500 caractères maximum)', 'submit': 'Envoyer la demande de test',
        'success': 'Demande de test reçue dans la boîte locale. Aucune réservation effectuée.',
        'invalid': 'Vérifiez les champs signalés.', 'arrival_error': 'Choisissez aujourd’hui ou une date ultérieure.',
        'departure_error': 'Choisissez une date après l’arrivée.', 'guests_error': f'Saisissez un entier de 1 à {MAX_GUESTS}.',
        'full_name_error': f'Saisissez vos nom et prénom sur une seule ligne, avec au maximum {MAX_NAME_LENGTH} caractères et sans caractères de contrôle.',
        'email_error': 'Utilisez une adresse fictive se terminant par @example.invalid.', 'note_error': 'Limitez votre message à 500 caractères.',
        'retry': 'Échec de l’envoi. Vos informations figurent ci-dessous. Réessayez ou contactez l’hôte directement.',
        'expired': 'Le formulaire a expiré ou a changé. Vérifiez vos informations avant un nouvel envoi.',
        'limit': 'Trop de tentatives. Patientez une minute avant de réessayer.',
    },
}


LIVE_COPY = {
    'en': {
        'intro': 'Tell the host your preferred dates. This form does not check availability, make a booking or take payment.',
        'privacy': 'Cloudflare sends your dates, guest count, reply email, full name and optional note to the host’s Gmail inbox. The host uses them to answer and manage your enquiry. Please leave out payment details and other sensitive information. Contact the host by email to ask about your data.',
        'submit': 'Send enquiry',
        'success': 'Your enquiry was sent for delivery. The host can reply by email. No reservation has been made.',
        'arrival_error': 'Choose today or a date within the next two years.',
        'departure_error': 'Choose a later date within the next two years.',
        'email_error': 'Enter a valid reply email address.',
        'retry': 'We couldn’t confirm that your enquiry was sent. Your details are still below. You can contact the host directly using the links below.',
        'sending': 'Sending your enquiry…',
    },
    'fr': {
        'intro': 'Indiquez vos dates souhaitées. Ce formulaire ne vérifie pas les disponibilités, ne réserve pas l’appartement et ne prend aucun paiement.',
        'privacy': 'Cloudflare transmet vos dates, le nombre de personnes, votre e-mail de réponse, vos nom et prénom, ainsi que votre message facultatif à la boîte Gmail de l’hôte. L’hôte utilise ces données pour répondre à votre demande et en assurer le suivi. Merci de ne pas communiquer de données de paiement ni d’autres informations sensibles. Pour toute question sur vos données, écrivez à l’hôte.',
        'submit': 'Envoyer la demande',
        'success': 'Votre demande a été envoyée pour remise à l’hôte, qui pourra vous répondre par e-mail. Aucune réservation n’a été effectuée.',
        'arrival_error': 'Choisissez une date entre aujourd’hui et les deux prochaines années.',
        'departure_error': 'Choisissez une date ultérieure dans les deux prochaines années.',
        'email_error': 'Saisissez une adresse e-mail de réponse valide.',
        'retry': 'Nous n’avons pas pu confirmer l’envoi de votre demande. Vos informations figurent toujours ci-dessous. Vous pouvez contacter l’hôte directement grâce aux liens ci-dessous.',
        'sending': 'Envoi de votre demande…',
    },
}


# Each control shares its field name with server-side validation.
FIELDS = ('arrival', 'departure', 'guests', 'full_name', 'email', 'note')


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


def render_form(lang, token, minimum_date, values=None, errors=(), message='', *, live=False):
    c = COPY[lang] | LIVE_COPY[lang] if live else COPY[lang]
    other = 'fr' if lang == 'en' else 'en'
    values = values or {}
    parts = [f'<div lang="{lang}"><h2>{c["title"]}</h2>',
             f'<a lang="{other}" hreflang="{other}" href="{enquiry_url(other)}">{c["switch"]}</a>',
             f'<p>{c["intro"]}</p><p>{c["privacy" if live else "preview"]}</p>']
    if message:
        role = 'status' if message == 'success' else 'alert'
        parts.append(f'<p role="{role}" tabindex="-1" autofocus><strong>{c[message]}</strong></p>')
    if message != 'success':
        if live:
            messages = ' '.join(f'data-{key}="{escape(c[key], quote=True)}"'
                                for key in ('success', 'invalid', 'limit', 'retry', 'sending'))
            parts.extend([f'<p role="status" tabindex="-1" {messages}></p>',
                          '<form method="post" action="/api/enquiry">'])
        else:
            parts.extend([f'<form method="post" action="{enquiry_url(lang, for_post=True)}">',
                          f'<input type="hidden" name="token" value="{escape(token, quote=True)}">'])
        parts.append('<label class="trap" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>')
        attributes = {
            'arrival': 'type="date"' if live else f'type="date" min="{minimum_date}"',
            'departure': 'type="date"',
            'guests': f'type="number" min="1" max="{MAX_GUESTS}"',
            'full_name': f'type="text" maxlength="{MAX_NAME_LENGTH}" autocomplete="name"',
            'email': 'type="email" maxlength="254" autocomplete="email"' if live else 'type="email" autocomplete="off"',
            'note': '',
        }
        for name in FIELDS:
            attrs = attributes[name]
            value = escape(values.get(name, ''), quote=True)
            error = (f'<span id="{name}-error" hidden>{c[name + "_error"]}</span>' if live else '')
            if name in errors:
                attrs += f' aria-invalid="true" aria-describedby="{name}-error"'
                error = f'<span id="{name}-error">{c[name + "_error"]}</span>'
            control = (f'<textarea name="note" maxlength="500" {attrs}>{value}</textarea>' if name == 'note'
                       else f'<input name="{name}" {attrs} required value="{value}">')
            parts.append(f'<label>{c[name]}{control}</label>{error}')
        parts.append(f'<button>{c["submit"]}</button></form>')
    parts.append('</div>')
    return ''.join(parts)


def render_live_forms():
    templates = (f'<template data-enquiry-locale="{lang}">'
                 f'{render_form(lang, "", None, live=True)}</template>' for lang in LOCALES)
    return ('<div id="enquiry-form"></div>' + ''.join(templates)
            + '<script src="/scripts/enquiry.js?v=2" defer></script>')


def contact_page(form):
    template = (ROOT / CONTACT_ROUTE.lstrip('/')).read_text(encoding='utf-8')
    if template.count(FORM_SLOT) != 1:
        raise ValueError('Contact template must have one enquiry form slot')
    return template.replace(FORM_SLOT, form)
