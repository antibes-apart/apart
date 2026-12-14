import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { describe, it, mock } from 'node:test';
import worker from './index.mjs';
import smokeWorker from './smoke.mjs';

const origin = 'https://www.apartantibes.com';
const url = origin + '/api/enquiry';
const parisDate = new Intl.DateTimeFormat('fr-CA', {
    timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit',
});
const day = 86_400_000;
const today = Date.parse(parisDate.format(new Date()));
const date = days => new Date(today + days * day).toISOString().slice(0, 10);
const sample = {
    locale: 'fr', arrival: date(1), departure: date(3), guests: '2',
    email: 'visitor+enquiry@example.com', note: 'Séjour\r\n<b>Bonjour</b>', website: '',
};

function bindings() {
    return {
        EMAIL: { send: mock.fn(async () => ({ messageId: 'synthetic-only' })) },
        ENQUIRY_RATE: { limit: mock.fn(async () => ({ success: true })) },
        ENQUIRY_BUDGET: { limit: mock.fn(async () => ({ success: true })) },
    };
}

function submit(env, { data = sample, headers = {}, endpoint = url, method = 'POST', body, entry = worker } = {}) {
    return entry.fetch(new Request(endpoint, {
        method,
        headers: {
            Origin: origin, 'Sec-Fetch-Site': 'same-origin',
            'Content-Type': 'application/json', 'CF-Connecting-IP': '192.0.2.1',
            ...headers,
        },
        body: method === 'POST' ? (body ?? JSON.stringify(data)) : undefined,
        duplex: 'half',
    }), env);
}

describe('Production Worker entry point', () => {
    it('sends one plaintext message through the fixed binding and acknowledges acceptance', async () => {
        const env = bindings();
        const response = await submit(env);
        assert.equal(response.status, 200);
        assert.deepEqual(await response.json(), { ok: true });
        assert.equal(response.headers.get('cache-control'), 'no-store');
        assert.equal(env.EMAIL.send.mock.callCount(), 1);
        const [message] = env.EMAIL.send.mock.calls[0].arguments;
        assert.deepEqual(message, {
            from: 'enquiries@apartantibes.com', to: 'antibescharmingapartment@gmail.com',
            subject: 'Apart Antibes booking enquiry', replyTo: sample.email,
            text: [
                'Booking enquiry from www.apartantibes.com', '',
                `Arrival: ${date(1)}`, `Departure: ${date(3)}`, 'Guests: 2',
                `Reply email (visitor supplied): ${sample.email}`, 'Form language: fr',
                '', 'Visitor note:', '  Séjour', '  <b>Bonjour</b>',
            ].join('\n'),
        });
        const [{ key }] = env.ENQUIRY_RATE.limit.mock.calls[0].arguments;
        assert.match(key, /^[0-9a-f]{64}$/);
        assert.equal(env.ENQUIRY_BUDGET.limit.mock.callCount(), 1);
    });

    it('rejects the wrong URL, method, origins and content type before invoking a binding', async () => {
        const env = bindings();
        for (const [expected, options] of [
            [404, { endpoint: 'https://apartantibes.com/api/enquiry' }],
            [404, { endpoint: origin + '/contact.html' }],
            [404, { endpoint: url + '?foo=bar' }],
            [405, { method: 'GET' }],
            [405, { method: 'OPTIONS' }],
            [403, { headers: { Origin: 'https://apartantibes.com' } }],
            [403, { headers: { Origin: '' } }],
            [403, { headers: { 'Sec-Fetch-Site': 'cross-site' } }],
            [415, { headers: { 'Content-Type': 'text/plain' } }],
        ]) {
            const response = await submit(env, options);
            assert.equal(response.status, expected);
            assert.equal(response.headers.has('Access-Control-Allow-Origin'), false);
        }
        assert.equal(env.ENQUIRY_RATE.limit.mock.callCount(), 0);
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('caps streamed bodies and rejects malformed JSON, unexpected data and spam', async () => {
        const env = bindings();
        const stream = new ReadableStream({
            start(controller) {
                controller.enqueue(new Uint8Array(4096));
                controller.enqueue(new Uint8Array(1));
                controller.close();
            },
        });
        for (const [expected, options] of [
            [413, { body: stream }],
            [413, { headers: { 'Content-Length': '4097' } }],
            [400, { body: new Uint8Array([0xff]) }],
            [400, { body: '{' }],
            [400, { data: null }],
            [400, { data: { ...sample, locale: 'es' } }],
            [400, { data: { ...sample, guests: 2 } }],
            [400, { data: { ...sample, website: 'filled by bot' } }],
            [400, { data: { ...sample, to: 'unlisted@example.com' } }],
        ]) {
            assert.equal((await submit(env, options)).status, expected);
        }
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('rejects invalid calendar dates and header or body injection before sending', async () => {
        const env = bindings();
        for (const [field, value] of [
            ['arrival', date(-1)], ['arrival', '2027-02-31'], ['arrival', date(731)],
            ['departure', sample.arrival], ['departure', '2028-02-30'], ['departure', date(731)],
            ['guests', '100'], ['guests', '2\n'], ['guests', '1.5'],
            ['email', 'a@example.com\r\nBcc:b@example.com'], ['email', 'a@example.com\n'],
            ['email', 'a@example.com,b@example.com'], ['email', 'a@localhost'],
            ['note', 'x'.repeat(501)], ['note', '\x00'],
        ]) {
            const response = await submit(env, { data: { ...sample, [field]: value } });
            assert.equal(response.status, 422, field);
            assert.ok((await response.json()).fields.includes(field));
        }
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('enforces both rate limits and fails closed if a limiter or trusted IP is missing', async () => {
        const env = bindings();
        env.ENQUIRY_RATE.limit.mock.mockImplementationOnce(async () => ({ success: false }));
        const limited = await submit(env);
        assert.equal(limited.status, 429);
        assert.equal(limited.headers.get('Retry-After'), '60');
        assert.equal(env.ENQUIRY_BUDGET.limit.mock.callCount(), 0);
        env.ENQUIRY_BUDGET.limit.mock.mockImplementationOnce(async () => ({ success: false }));
        assert.equal((await submit(env)).status, 429);
        assert.equal((await submit(env, { headers: { 'CF-Connecting-IP': '' } })).status, 503);
        delete env.ENQUIRY_RATE;
        assert.equal((await submit(env)).status, 503);
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('returns generic errors for missing bindings, provider rejection and absent acceptance', async () => {
        const env = bindings();
        const log = mock.method(console, 'warn', () => {});
        try {
            const email = env.EMAIL;
            delete env.EMAIL;
            assert.equal((await submit(env)).status, 503);
            env.EMAIL = email;
            env.EMAIL.send.mock.mockImplementationOnce(async () => {
                throw new Error('Private synthetic exception with visitor@example.com');
            });
            env.EMAIL.send.mock.mockImplementationOnce(async () => ({}), 1);
            for (let i = 0; i < 2; i++) {
                const response = await submit(env);
                assert.equal(response.status, 503);
                assert.deepEqual(await response.json(), { ok: false, code: 'unavailable' });
            }
            assert.deepEqual(log.mock.calls.map(call => call.arguments), [
                ['enquiry_email_binding_missing'],
                ['enquiry_email_send_failed'],
                ['enquiry_email_acceptance_missing'],
            ]);
        } finally {
            log.mock.restore();
        }
    });

    it('separates the smoke and live bundles for the same isolated route', () => {
        const live = JSON.parse(readFileSync(new URL('wrangler.dashboard-live.json', import.meta.url)));
        const smoke = JSON.parse(readFileSync(new URL('wrangler.dashboard-smoke.json', import.meta.url)));
        assert.equal(live.name, 'apart');
        assert.equal(live.main, 'index.mjs');
        assert.equal(live.workers_dev, false);
        assert.equal(live.preview_urls, false);
        assert.deepEqual(live.routes, [{ pattern: url, zone_name: 'apartantibes.com' }]);
        assert.equal(live.keep_vars, undefined);
        assert.equal(smoke.main, 'smoke.mjs');
        assert.equal(smoke.keep_vars, true);
        delete smoke.keep_vars;
        assert.deepEqual({ ...smoke, main: live.main }, live);
    });
});

describe('Dashboard smoke Worker entry point', () => {
    const token = 'abc01234'.repeat(8);
    const payload = {
        ...sample,
        locale: 'en',
        email: 'smoke@example.com',
        note: 'Synthetic Apart Antibes delivery check',
    };

    function run(env, { secret = token, data = payload, headers = {}, ...options } = {}) {
        return submit(env, {
            ...options, entry: smokeWorker, data,
            headers: { 'X-Apart-Smoke-Token': secret, ...headers },
        });
    }

    it('fails closed for absent, malformed, duplicate and incorrect secrets', async () => {
        const env = bindings();
        for (const configured of [undefined, '', 'short', 'A'.repeat(64)]) {
            env.APART_SMOKE_TOKEN = configured;
            assert.equal((await run(env)).status, 403);
        }
        env.APART_SMOKE_TOKEN = token;
        assert.equal((await submit(env, { data: payload, entry: smokeWorker })).status, 403);
        for (const secret of ['', 'a'.repeat(63), 'g'.repeat(64), token.toUpperCase(),
                              '0'.repeat(64), `${token}, ${token}`]) {
            assert.equal((await run(env, { secret })).status, 403);
        }
        assert.equal(env.ENQUIRY_RATE.limit.mock.callCount(), 0);
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('rejects ordinary and altered enquiries even with the correct secret', async () => {
        const env = { ...bindings(), APART_SMOKE_TOKEN: token };
        assert.equal((await run(env, { data: sample })).status, 400);
        for (const data of [
            { ...payload, locale: 'fr' }, { ...payload, arrival: date(2) },
            { ...payload, departure: date(4) }, { ...payload, guests: '3' },
            { ...payload, email: sample.email }, { ...payload, note: payload.note + '\n' },
            { ...payload, website: 'bot' }, { ...payload, to: 'elsewhere@example.com' },
            { ...payload, note: undefined },
        ]) {
            assert.equal((await run(env, { data })).status, 400);
        }
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('shares route, origin, request size and rate limits before sending', async () => {
        const env = { ...bindings(), APART_SMOKE_TOKEN: token };
        assert.equal((await run(env, { endpoint: url + '/other' })).status, 404);
        assert.equal((await run(env, { headers: { Origin: 'https://apartantibes.com' } })).status, 403);
        assert.equal((await run(env, { body: 'x'.repeat(4097) })).status, 413);
        env.ENQUIRY_RATE.limit.mock.mockImplementationOnce(async () => ({ success: false }));
        assert.equal((await run(env)).status, 429);
        env.ENQUIRY_BUDGET.limit.mock.mockImplementationOnce(async () => ({ success: false }));
        assert.equal((await run(env)).status, 429);
        assert.equal(env.EMAIL.send.mock.callCount(), 0);
    });

    it('sends only the synthetic enquiry to the fixed inbox after authenticating', async () => {
        const env = { ...bindings(), APART_SMOKE_TOKEN: token };
        const response = await run(env);
        assert.equal(response.status, 200);
        assert.deepEqual(await response.json(), { ok: true });
        assert.equal(env.EMAIL.send.mock.callCount(), 1);
        const [message] = env.EMAIL.send.mock.calls[0].arguments;
        assert.equal(message.from, 'enquiries@apartantibes.com');
        assert.equal(message.to, 'antibescharmingapartment@gmail.com');
        assert.equal(message.replyTo, payload.email);
        assert.ok(message.text.endsWith(payload.note));
        assert.doesNotMatch(JSON.stringify(message), new RegExp(token));
    });

    it('requires genuine provider acceptance and never returns provider errors or IDs', async () => {
        const env = { ...bindings(), APART_SMOKE_TOKEN: token };
        env.EMAIL.send.mock.mockImplementationOnce(async () => ({ ok: true }));
        env.EMAIL.send.mock.mockImplementationOnce(async () => ({ messageId: ' ' }), 1);
        env.EMAIL.send.mock.mockImplementationOnce(async () => { throw new Error(token); }, 2);
        for (let attempt = 0; attempt < 3; attempt++) {
            const response = await run(env);
            assert.equal(response.status, 503);
            assert.deepEqual(await response.json(), { ok: false, code: 'unavailable' });
        }
    });

    it('leaves live enquiries independent of the smoke secret or its header', async () => {
        const env = { ...bindings(), APART_SMOKE_TOKEN: 'incorrectly retained' };
        for (const headers of [{}, { 'X-Apart-Smoke-Token': token }]) {
            const response = await submit(env, { data: sample, headers });
            assert.equal(response.status, 200);
            assert.deepEqual(await response.json(), { ok: true });
        }
        assert.equal(env.EMAIL.send.mock.callCount(), 2);
        for (const { arguments: [message] } of env.EMAIL.send.mock.calls) {
            assert.equal(message.replyTo, sample.email);
        }
    });
});
