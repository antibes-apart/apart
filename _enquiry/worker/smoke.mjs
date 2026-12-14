import { timingSafeEqual } from 'node:crypto';
import { DAY, handleEnquiry } from './index.mjs';

const encoder = new TextEncoder();

function validToken(value) {
    return typeof value === 'string' && value.length === 64 && /^[0-9a-f]+$/.test(value);
}

function authorize(request, env) {
    const expected = env.APART_SMOKE_TOKEN;
    const supplied = request.headers.get('X-Apart-Smoke-Token');
    return validToken(expected) && validToken(supplied)
        && timingSafeEqual(encoder.encode(expected), encoder.encode(supplied));
}

function matchPayload(payload, today) {
    const parisMidnight = Date.parse(today);
    const dateIn = days => new Date(parisMidnight + days * DAY).toISOString().slice(0, 10);
    return !Object.hasOwn(payload, 'full_name')
        && payload.locale === 'en'
        && payload.arrival === dateIn(1)
        && payload.departure === dateIn(3)
        && payload.guests === '2'
        && payload.email === 'smoke@example.com'
        && payload.note === 'Synthetic Apart Antibes delivery check';
}

export default {
    fetch(request, env) {
        return handleEnquiry(request, env, { authorize, matchPayload, requireFullName: false });
    },
};
