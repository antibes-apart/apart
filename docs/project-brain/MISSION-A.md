# Mission A review record · 14 December 2026

**REVIEW · steps 01–09 · feature/apart-mission-a-enquiry**  
Tested implementation: `db51de0891fdc894d5e6e906c4a870ea9412a86d`. Base: `69444df890584bcd2df71fa4d9561831379b29a8`. Documentation commits follow the implementation. [Review comparison](https://github.com/antibes-apart/apart/compare/main...feature/apart-mission-a-enquiry).

## Public baseline and canonical repair (01–02)

The sole project checkout had the matching GitHub origin, a clean tree and the remote main SHA above. GitHub Pages reported a legacy build from main at /, with the latest successful build at that same SHA. Root CNAME and the Pages API identify www.apartantibes.com. No release action was taken.

Read-only public views reproduced the same apartment homepage at / and /index.html. Following the Home link from /index.html returned /index.html. About and Contact resolved separately but shared the homepage heading and title. Contact exposed the email and WhatsApp actions and published seasonal rates. The HTML at the verified Pages build revision contained no canonical tags. Direct requests for live origin headers/source were blocked by the Cloud outbound proxy (CONNECT 403), so exact redirect chains, any edge-injected canonical and a fresh raw sitemap response remain unverified. [Home](https://www.apartantibes.com/) · [Alias](https://www.apartantibes.com/index.html) · [About](https://www.apartantibes.com/about.html) · [Contact](https://www.apartantibes.com/contact.html).

The candidate points home links to /, canonicalizes the alias to / and gives each of the three sitemap destinations distinct metadata. The existing sitemap, robots file, domain and routing configuration have no diff. The supplied Search Console URL-prefix baseline is 0 clicks and 78 impressions for 13 Sep–12 Dec 2026, three indexed URLs, and one /index.html duplicate. No indexing request or new measurement.

## Enquiry contract and delivery (03–07)

Home’s rates and About’s apartment description lead to the enquiry in English or French. The preview serves both languages at /contact.html; the form, validation, retry and acknowledgement work without JavaScript. Static Pages serves the bilingual direct-contact fallback at the same anchor. Email, WhatsApp, telephone and published tariff guidance are retained. No quote, inventory check, payment or reservation is generated.

Arrival uses the Antibes civil date. Departure must follow arrival. The guest field accepts whole numbers 1–99 as an input bound, with occupancy left for the host to assess. The reply address is required; the isolated simulator accepts only fictional addresses at example.invalid. Notes are optional, maximum 500 characters.

A native POST stays on the same origin. The preview limits request size, uses a honeypot, time-limited signed tokens and a shared 30-attempts-per-minute limit for the local process. The synchronous server serializes acceptance. An identical accepted submission replays its acknowledgement; changed fields on an accepted token require fresh confirmation. Failure leaves the fields available and the token retryable. The simulated inbox counts acceptance then discards the body. No external delivery library, account or destination is configured.

Logs contain HTTP status only. The contact page omits third-party scripts and styles. Browser responses request no storage; the preview instructs crawlers not to index. In memory, accepted token IDs and keyed payload digests expire at 30 minutes and are purged on the next submission or process exit. Throttle timestamps roll off after one minute on the next submission. Restarting the server resets all preview state.

## Acceptance and preview (08–09)

From the repository root with Python 3.10+ and system timezone data:

```sh
python3 _enquiry/app.py
```

Open http://127.0.0.1:3000/ on the same computer and follow **Enquire to book** beneath Seasonal Rates, or **Demander un séjour** on About. The service binds only to loopback. A GitHub PR page does not host the interactive preview.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s _enquiry -p test_app.py -v
PYTHONDONTWRITEBYTECODE=1 python3 _enquiry/test_browser.py
```

Four server test groups passed. They cover invalid/past dates, departure order, guest and note bounds, fictional reply address validation, markup escaping, oversized bodies, honeypot, token expiry, rate limiting, delivery failure, retry, duplicate acceptance and changed-payload rejection.

Headless Chromium using the installed Playwright passed three keyboard submission journeys: 1280px English from Home, 320px French without JS from About, and 320px English from Home. Each recovered from invalid dates; the French run also recovered from simulated delivery failure. Exactly three successful fake deliveries were counted. Checks included focus order, mobile overflow, fallback links, raw static contact HTML without JS, canonical selection for four URLs, distinct page titles, three sitemap entries and restricted access to server source, repository metadata and project notes on the preview. External browser requests were blocked in the test. No guest data, real recipient or production infrastructure was used. No dependency was installed or purchased.

## Production prerequisites and rollback

Review this PR before any publication. A merge to main would publish static pages via GitHub Pages; Pages cannot run this Python service. To launch live enquiries, approve a same-origin HTTPS service route, an authorized host destination and delivery credentials. Implement a production adapter with confirmed acceptance and provider-side idempotency, durable shared retry state, an appropriate abuse limit, retention and privacy terms. Review real-address validation and live wording alongside the adapter. Test the full route against a sandbox recipient and review live header/redirect behavior before release approval. Keep project notes outside the public site build at release.

To roll back a future approved release, route Contact to its static fallback, revert the grouped release via review and republish the previous Pages revision. Verify home, About, Contact, the sitemap and both contact links before removing the service route. Current production is still the original base. Mission B awaits a separate decision.
