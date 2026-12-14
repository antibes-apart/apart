const ORIGIN = 'https://www.apartantibes.com';
const PATH = '/api/enquiry';
const DESTINATION = 'antibescharmingapartment@gmail.com';
const SENDER = 'enquiries@apartantibes.com';
const MAX_BYTES = 4096;
const REQUIRED_FIELDS = ['locale', 'arrival', 'departure', 'guests', 'email', 'note', 'website'];
const FIELDS = [...REQUIRED_FIELDS, 'full_name'];
const MAX_NAME_LENGTH = 100;
export const DAY = 86_400_000;
const parisDate = new Intl.DateTimeFormat('fr-CA', {
    timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit',
});
const emailPattern = /^[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/i;

function respond(status, result, headers = {}) {
    return Response.json(result, {
        status,
        headers: {
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
            'X-Robots-Tag': 'noindex',
            ...headers,
        },
    });
}

async function readPayload(request) {
    const length = request.headers.get('Content-Length');
    if (length !== null && Number(length) > MAX_BYTES) {
        return { status: 413 };
    }
    if (!request.body) {
        return { status: 400 };
    }

    const reader = request.body.getReader();
    const bytes = new Uint8Array(MAX_BYTES);
    let offset = 0;
    try {
        for (;;) {
            const { done, value } = await reader.read();
            if (done) {
                const text = new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(0, offset));
                return { payload: JSON.parse(text) };
            }
            if (offset + value.byteLength > MAX_BYTES) {
                void reader.cancel().catch(() => {});
                return { status: 413 };
            }
            bytes.set(value, offset);
            offset += value.byteLength;
        }
    } catch {
        return { status: 400 };
    }
}

function dateValue(value) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value.length !== 10) {
        return NaN;
    }
    const timestamp = Date.parse(value);
    return Number.isFinite(timestamp) && new Date(timestamp).toISOString().slice(0, 10) === value
        ? timestamp
        : NaN;
}

function invalidFields(fields, today, requireFullName) {
    const errors = [];
    const arrival = dateValue(fields.arrival);
    const departure = dateValue(fields.departure);
    const latest = today + 730 * DAY;
    if (!(arrival >= today && arrival <= latest)) {
        errors.push('arrival');
    }
    if (!(departure > arrival && departure <= latest)) {
        errors.push('departure');
    }
    if (fields.guests.length !== 1 || !/^[1-5]$/.test(fields.guests)) {
        errors.push('guests');
    }
    const name = fields.full_name ?? '';
    // Keep joiners used in some scripts; reject other control characters and line separators.
    const nameWithoutJoiners = name.replace(/[\u200c\u200d]/gu, '');
    if ((requireFullName || Object.hasOwn(fields, 'full_name'))
        && (!nameWithoutJoiners.trim() || name.length > MAX_NAME_LENGTH
            || /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(nameWithoutJoiners))) {
        errors.push('full_name');
    }
    if (fields.email.length > 254 || fields.email.split('@')[0].length > 64
        || /\s/.test(fields.email) || !emailPattern.test(fields.email)) {
        errors.push('email');
    }
    if (fields.note.length > 500 || /[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u.test(fields.note)) {
        errors.push('note');
    }
    return errors;
}

async function checkRate(request, env, today) {
    const ip = request.headers.get('CF-Connecting-IP');
    if (!ip || !/^[0-9a-f:.]{3,45}$/i.test(ip)) {
        throw new Error('Cloudflare client IP is unavailable');
    }
    const data = new TextEncoder().encode(`apart-enquiry:${today}:${ip}`);
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
    const key = Array.from(digest, byte => byte.toString(16).padStart(2, '0')).join('');
    const client = await env.ENQUIRY_RATE.limit({ key });
    if (client.success !== true) {
        return false;
    }
    const location = await env.ENQUIRY_BUDGET.limit({ key: 'enquiry' });
    return location.success === true;
}

function emailFor(fields) {
    const name = fields.full_name?.trim();
    const note = fields.note.trim().replace(/\r\n?/g, '\n');
    const lines = [
        'Booking enquiry from www.apartantibes.com',
        '',
        `Arrival: ${fields.arrival}`,
        `Departure: ${fields.departure}`,
        `Guests: ${fields.guests}`,
    ];
    if (name) {
        lines.push(`Full name: ${name}`);
    }
    lines.push(
        `Reply email (visitor supplied): ${fields.email}`,
        `Form language: ${fields.locale}`,
    );
    if (note) {
        lines.push('', 'Visitor note:', ...note.split('\n').map(line => `  ${line}`));
    }
    return {
        from: SENDER,
        to: DESTINATION,
        subject: 'Apart Antibes booking enquiry',
        replyTo: fields.email,
        text: lines.join('\n'),
    };
}

function unavailable(event) {
    // Event labels are fixed. Provider exceptions can include message data.
    console.warn(event);
    return respond(503, { ok: false, code: 'unavailable' });
}

export async function handleEnquiry(request, env, { authorize, matchPayload, requireFullName = true } = {}) {
    const url = new URL(request.url);
    if (url.origin !== ORIGIN || url.pathname !== PATH || url.search) {
        return respond(404, { ok: false });
    }
    if (request.method !== 'POST') {
        return respond(405, { ok: false }, { Allow: 'POST' });
    }
    const site = request.headers.get('Sec-Fetch-Site');
    if (request.headers.get('Origin') !== ORIGIN || (site && site !== 'same-origin')) {
        return respond(403, { ok: false });
    }
    if (authorize && !authorize(request, env)) {
        return respond(403, { ok: false });
    }
    if (request.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') {
        return respond(415, { ok: false });
    }
    if (typeof env.EMAIL?.send !== 'function') {
        return unavailable('enquiry_email_binding_missing');
    }

    const today = parisDate.format(new Date());
    try {
        if (!await checkRate(request, env, today)) {
            return respond(429, { ok: false, code: 'limit' }, { 'Retry-After': '60' });
        }
    } catch {
        return unavailable('enquiry_rate_unavailable');
    }

    const { status, payload } = await readPayload(request);
    if (status) {
        return respond(status, { ok: false });
    }
    if (!payload || typeof payload !== 'object'
        || REQUIRED_FIELDS.some(field => !Object.hasOwn(payload, field))
        || Object.entries(payload).some(([field, value]) => !FIELDS.includes(field) || typeof value !== 'string')
        || !['en', 'fr'].includes(payload.locale) || payload.website !== '') {
        return respond(400, { ok: false });
    }
    if (matchPayload && !matchPayload(payload, today)) {
        return respond(400, { ok: false });
    }
    const fields = invalidFields(payload, dateValue(today), requireFullName);
    if (fields.length) {
        return respond(422, { ok: false, code: 'invalid', fields });
    }
    try {
        const result = await env.EMAIL.send(emailFor(payload));
        if (typeof result?.messageId !== 'string' || !result.messageId.trim()) {
            return unavailable('enquiry_email_acceptance_missing');
        }
    } catch {
        return unavailable('enquiry_email_send_failed');
    }
    return respond(200, { ok: true });
}

export default {
    fetch(request, env) {
        return handleEnquiry(request, env);
    },
};
