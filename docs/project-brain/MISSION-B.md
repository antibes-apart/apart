# Mission B review record

**REVIEW · steps 10–16 · feature/apart-mission-b-commerce**

Mission B starts from the exact open [Mission A PR #1](https://github.com/antibes-apart/apart/pull/1) head `028f1a9b69f0fa17d68949048e432d99fb7eda30`. The comparison base is `feature/apart-mission-a-enquiry`. See the handover below for the tested revision and PR status.

## Commerce presentation · 10–11, 16

The shared contract in `_enquiry/presentation.py` renders an English and a French CTA with an inline tariff note and the same stable enquiry destination. The variant identifies context and limits copy to verified guidance. Home uses the **home** variant under Seasonal Rates. About uses the **guide** variant after the apartment and day-trip description. The **itinerary** and **calculator** variants pass the renderer checks and are available when those pages exist. No new routes or rate values were introduced.

Each link works as ordinary HTML at `/contact.html#enquiry` or `/contact.html?lang=fr#enquiry`. Both resolve to email and WhatsApp fallback links on the static build. The bilingual presentation contract supplies the fallback markup, form labels, messages, fields and locale URLs. The local preview fills the Contact slot with the form on GET, accepts a native POST, and uses the Mission A simulator for synthetic acceptance. The Pages candidate has a static Contact page with both fallback channels.

Run `PYTHONDONTWRITEBYTECODE=1 python3 _enquiry/build_public.py --sync` after changing CTA or fallback copy. The checked-in blocks preserve the same static HTML for legacy serving. The build verifies that they match the renderer.

## Proposed reporting · 12–13

The synthetic fixture in `_enquiry/test_release.py` represents a private, internal report. The fixture contains four aggregate fields and no real data. The repository is public, so any future real report requires an access-controlled home outside this repository, its CI artifacts and the Pages site.

| Field | Proposed meaning |
| --- | --- |
| `period_start` | Start date of the reporting week in Europe/Paris |
| `cta_clicks` | Total activations of an enquiry CTA. No unique visitor count or cross-page identity |
| `accepted_enquiries` | Successful new host deliveries counted once after acceptance. A failure, invalid request or replay adds zero |
| `confirmed_reservations` | Independently confirmed host bookings. A click or accepted enquiry adds zero |

The fixture tests a week with two simulated activations, an invalid request, a delivery failure, a new acceptance and a replay. It expects two clicks, one accepted enquiry and zero confirmations. A future report must handle unavailable booking counts as unavailable. It cannot derive booking conversion from a ratio of unrelated period totals.

Before any collection, review consent, necessity, handling, retention, deletion and access with the owner. The proposed minimum is one site-wide weekly row, aggregate counters only and a 90-day rolling retention subject to that review. Suppress low-count reporting outside authorized operators. Exclude emails, IPs, identifiers, enquiry contents, stay dates, user-level events and URL parameters. The test harness uses synthetic fields only. Mission B adds no runtime collection, analytics hook, changes to the existing cookie behaviour or data export.

## Build, preview and checks · 14–15

From the repository root, using Python 3.10+ with timezone data, Node for JS syntax checks, and Playwright with Chromium for the browser checks:

```sh
export PYTHONDONTWRITEBYTECODE=1
artifact_dir=$(mktemp -d)
python3 _enquiry/build_public.py --check
python3 _enquiry/build_public.py --output "$artifact_dir/public"
python3 -m unittest discover -s _enquiry -p test_app.py -v
python3 -m unittest discover -s _enquiry -p test_release.py -v
python3 _enquiry/test_browser.py
python3 _enquiry/test_public_browser.py "$artifact_dir/public"
for script in scripts/*.js; do node --check "$script" || exit; done
```

The builder requires a fresh output directory and copies the explicit list in `_enquiry/site_contract.py`. The artifact retains the three canonical routes, the `/index.html` alias, the existing domain and verification file, robots and sitemap. The Contact form slot is stripped. Source, tests, project plans, fixtures, repository metadata, configuration and mock delivery endpoints are outside the artifact.

The PR workflow checks the exact head of this repository's Mission B PR targeting Mission A, with read-only contents permissions. It builds and tests over loopback and uploads a static ZIP for seven days. It has no Pages deployment job, production environment or credentials. The ZIP can be inspected and served locally. GitHub exposes artifact downloads according to its Actions access rules. The interactive synthetic inbox runs separately on loopback with `PYTHONDONTWRITEBYTECODE=1 python3 _enquiry/app.py`.

Acceptance covers generated markup and locale validation, canonical and sitemap parity, local asset references, unique IDs, static HTML and page size budgets, and HTTP rejection of private paths and POSTs against the artifact. Headless Chromium covers four actual Tab/Enter journeys at 320 px with JS disabled across both languages on Home and About. The prior suite covers three synthetic enquiry submissions at desktop and mobile widths, including French with JS disabled and recovery from a delivery failure. Browser tests block external requests and do not activate either direct contact link.

## Production release and rollback · future approval

GitHub Pages reported the legacy source as `main` at `/` with the custom domain `www.apartantibes.com`. Publishing from that source would bypass the artifact allowlist. Keep both stacked PRs outside that publication path until an authorized owner approves a controlled source change. [GitHub Pages publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages-site/configuring-a-publishing-source-for-your-github-pages-site)

1. Record the current Pages source, last successful deployment revision, custom domain, HTTPS state, route checks and a known-good static artifact for rollback. Pin a tested candidate SHA and retain its ZIP and checksum.
2. With owner approval, configure a separate Pages publication path using only the verified artifact. Require an explicit production review and a trusted release ref. A reviewed future Pages workflow or a dedicated branch populated solely with published files can enforce this boundary. Keep the domain and TLS settings. Verify that any source switch serves the approved content before relying on it.
3. For the static candidate, verify canonical URLs, `/index.html` canonicalization, sitemap, robots, domain and HTTPS, accessibility, and direct contact fallback. Compare the served files with the reviewed artifact and verify server code, notes, fixtures and mock routes are unavailable. Use synthetic tests and do not send a live guest message during release checks.
4. Real enquiries are a separate activation. They require separately approved same-origin HTTPS routing, a host-approved destination and delivery adapter, production secrets held outside the repo and static build, and privacy, abuse, idempotency and retention decisions. Gate activation on a sandbox test of delivery acceptance and failure recovery.
5. If the release must be rolled back, first restore the static Contact fallback if live routing was enabled. Republish the recorded known-good allowlisted artifact through the approved publication path. Verify the same URLs, domain, robots, sitemap and contact links before closing the rollback. Do not republish a raw source tree as a shortcut.

No production release, merge, purchase, live message, or collection was performed. The deployment candidate is the static artifact for owner review.

## Handover

- Review is in [draft PR #2](https://github.com/antibes-apart/apart/pull/2), targeting the pinned Mission A branch. PR #1 was verified open and unmerged.
- The tested implementation commit is [`93e10490b4905e7b61c40687b73ace767420a5b0`](https://github.com/antibes-apart/apart/commit/93e10490b4905e7b61c40687b73ace767420a5b0). The follow-up handover commit changes project documentation only. The PR shows the current head SHA.
- Local proof at the implementation commit includes seven passing unit test groups, three synthetic enquiry browser journeys, four 320 px no-JS keyboard journeys against the artifact, JavaScript syntax checks and generated markup checks. The artifact contains 27 files totaling 4,167,544 bytes. Its manifest digest is `43f9e3c748feebfc0a3b529630702b4cf03b0bbd99ba7487ccdcc719d0d32b00` (SHA-256 of the sorted `sha256sum`-format lines with artifact-relative paths and LF endings).
- [GitHub Actions run for the tested implementation](https://github.com/antibes-apart/apart/actions/runs/49305888768) provides the check results and downloadable static ZIP after a successful upload. Cloud browser checks used loopback inside the isolated environment. There is no hosted site preview.
- Pages reported its latest successful build at `69444df890584bcd2df71fa4d9561831379b29a8`. No new services or purchases were provisioned. The publication approval and real-delivery dependencies above remain open. Mission C remains queued for the parent’s decision.
