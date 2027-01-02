# Apart Antibes — Master Execution Plan (50 steps)

[Apart research procedure](APART-SEO.md) · REVIEW · [PR #58](https://github.com/antibes-apart/apart/pull/58). Activation requires a verified live cycle.
**Objective:** turn the site into a useful French Riviera trip-planning product that generates qualified direct booking enquiries. An enquiry is not a reservation. Current baseline: [Search Console checkpoint](README.md), 78 Web impressions and 0 clicks from 13 Sep to 12 Dec 2026; 3 indexed URLs, one duplicate /index.html. Do not equate visits, submitted enquiries, confirmed reservations or revenue.

## Work agreement

This plan applies only to [antibes-apart/apart](https://github.com/antibes-apart/apart); Cook & Collect's methodology, schedules, environment, code and secrets are unchanged. Codex Cloud is the primary implementation agent, with an Apart-only saved environment and repo. Dot owns strategy, evidence, brief, acceptance and release decisions. Start one substantial mission per Cloud session, complete all related steps without pausing, and leave one cohesive PR per releasable increment. Group closely related changes; don't repeat accepted work. Use stronger reasoning selectively for architecture and hard trade-offs, Standard speed, no credit purchases or allowance resets. Allow at most one active Apart implementation, and defer launching it if it would jeopardize shared capacity for Cook & Collect. Lightweight research and private review can continue without Codex quota.

On completion verify exact commit, tests, preview, scope and rollback; update the tracker and then dispatch the next unblocked mission when budget and environment allow. A native follow-up may check a running mission; never assume a session, trigger or deploy exists without confirmation. Ordinary engineering and SEO decisions do not require the owner. Escalate only sensitive access, new cost, material business decisions, production approval under agreed scope, or unresolved delivery/privacy risks. No worker from the Cook & Collect environment; no cross-project datasets, credentials, tracking, automations or production changes.

**Per mission record:** status (TODO / RUNNING / REVIEW / LIVE / BLOCKED / DONE), completed steps, exact branch/commit/PR, checks and output links, verified production state, measured costs, unresolved dependencies and next mission. Keep this table authoritative; add an execution log only for detail. Code, configuration and approved public sources belong in GitHub; customer data, tokens and private reports do not.

| Mission | Steps | Status | Exit deliverable and dependency |
|---|---:|---|---|
| A. Booking enquiry launch candidate | 01–09 | REVIEW — [PR #1](https://github.com/antibes-apart/apart/pull/1) | End-to-end test enquiry in preview, conversion-friendly contact flow, initial SEO repair; real destination/production credentials and release are separate |
| B. Shared commerce and release foundation | 10–16 | REVIEW — draft [PR #2](https://github.com/antibes-apart/apart/pull/2) | Reusable CTA/form contract and safe grouped delivery pipeline; uses A |
| Priority follow-on: Booking enquiry email | A/B production delivery | REVIEW — [draft PR #5](https://github.com/antibes-apart/apart/pull/5) | Native Cloudflare Email Sending Worker and allowlisted FR/EN frontend. Owner inbox smoke test and explicit opt-in publication are pending. [Launch checklist](https://github.com/antibes-apart/apart/blob/feature/apart-enquiry-email/docs/project-brain/BOOKING-EMAIL.md) |
| Follow-on: Sitewide contact shortcuts | A/B enquiry usability | REVIEW — [draft PR #8](https://github.com/antibes-apart/apart/pull/8) | Persistent FR/EN enquiry, WhatsApp and Facebook shortcuts on Home, About and Contact. |
| C. Tourism data pipeline | 17–24 | DONE — [PR #4 merged](https://github.com/antibes-apart/apart/pull/4) | Reviewed reference pipeline merged at `6bafe7ccd9fd659f25765091e344d2ab804e3fba`. The site archive was unchanged. |
| D. Search and multilingual generator | 25–32 | LIVE — GitHub Pages confirmed deployment. Public HTTP verification is pending. | The approved FR/EN beach comparator, About navigation and two sitemap URLs were deployed. [PR #11](https://github.com/antibes-apart/apart/pull/11) · [Pages deploy](https://github.com/antibes-apart/apart/actions/runs/49393082527) |
| Follow-on: Car-free planning guides | D route release | DEPLOYED — [PR #12](https://github.com/antibes-apart/apart/pull/12) | Six FR/EN pages for Antibes, TER day trips and the Nice Airport transfer. GitHub Pages deployed and the parent independently verified all six HTTP 200, SEO metadata, localized enquiry links and 11 sitemap URLs. |
| E. Interactive planning tools | 33–40 | DEPLOYED — [PR #13](https://github.com/antibes-apart/apart/pull/13) | Four EN/FR tool pages. GitHub Pages confirmed deployment. Custom-domain verification and the owner's post-launch iPhone VoiceOver check are pending. |
| F. Production expansion | 41–46 | DEPLOYED + REVIEW — [PR #14](https://github.com/antibes-apart/apart/pull/14) | Steps 41–43 deployed. Step 44 read-only review prepared, step 45 closed with no proposal to expand, step 46 synthetic trial verified. Direct public-domain verification and the existing Search Console read remain pending. |
| G. Continuous optimization | 47–50 | TODO | Project-only monitoring and repeatable roadmap decisions without recurring manual exports |

## Owner-approved extension, steps 51–150

The [execution extension](Apart-Antibes-Execution-51-150.md) and its [50-candidate manifest](Apart-Antibes-50-Page-Candidates.csv) supplement this plan. The [append-only extension tracker](EXTENSION-TRACKER.md) records implementation and release outcomes. Existing steps 1–50 and the Search Console checkpoint remain in effect. Candidate rows and provisional source references require validation before use. Publication requires the existing scoped approval.

## A — Booking enquiry launch candidate

01. Pin the exact repo and production host; inventory existing deploy mechanism, 3 sitemap routes and contact paths. Record known Search Console findings without repeating broad audit.
02. Reproduce /index.html duplication and disambiguate home, About and Contact. Add self-canonicals, home-link normalization and page-specific metadata where confirmed; keep existing useful URLs and sitemap.
03. Define enquiry fields (arrival/departure, guest count, reply email, optional note), validation, languages, storage/retention, and clear no-availability/no-confirmation wording.
04. Implement accessible FR/EN enquiry UI using reusable components. Keep email/WhatsApp fallback when JS or delivery is unavailable; preserve existing contact channels.
05. Add an isolated delivery adapter with server-side validation, abuse controls and a fake inbox mode; no actual guest messages during tests and no paid provider assumed.
06. Confirm success only after accepted delivery response. Handle retries idempotently and show recoverable error states; log operational status without logging message contents.
07. Insert contextual Enquire to Book CTAs into current high-intent pages. Use published tariff guidance if verified; do not estimate availability or bind price.
08. Test mobile and desktop, accessibility, date and guest limits, invalid input, no JS, duplicate submit, delivery failure, and accidental exposure. Verify canonical and sitemap behavior.
09. Deliver a single preview PR with accepted test enquiry evidence, deployment/rollback instructions, and any production credential or approval dependency. No new calendar, checkout or booking confirmation.

## B — Shared commerce and release foundation

10. Extract a reusable conversion schema for CTA copy, locale, call site, tariff note, enquiry destination and fallbacks.
11. Implement a shared commercial renderer with validated variants for home, guide, itinerary and calculator; no intrusive overlay.
12. Define first-party measurement: successful enquiries vs clicks vs confirmed reservations; minimal aggregate fields, data retention and consent review before any collection.
13. Add a private reporting fixture and simulated conversion assertions; no sensitive data in analytics, Git, screenshots or URLs.
14. Set up PR build, lint, targeted tests and safe preview deployment. Make production environment separate with explicit secret boundaries.
15. Add SEO and performance regression checks (URL manifest, templates, accessibility and HTML output) and release/rollback runbook.
16. Prove the same component renders on two different non-duplicate surfaces; approve one deployment candidate without changing old URLs.

## C — Tourism data pipeline

17. Define an entity model for areas, places, transport stops, walking links, family amenities, costs and itinerary components.
18. Register authoritative sources, rights, terms, update cadence and the distinction between factual fields and copyrighted text/media. No data scraping that breaches access restrictions.
19. Implement incremental imports with retries, caching, rate limits and fixture-mode tests; prioritize official open datasets that do not require paid API access.
20. Normalize IDs, coordinates, names and locales; keep source URL, observation date, provenance and confidence per field.
21. Deduplicate entities conservatively and separate editorial inference from published facts; no forged or missing-data defaults that become claims.
22. Implement freshness thresholds for timetables, fares and opening hours. Expired facts are omitted or labelled; never show an unverified connection as live.
23. Add quality, licensing and image release gates. Store only allowed public fields and authorized images in public artifacts.
24. Demonstrate a rerunnable Antibes pilot dataset and a second run with one upstream change; only affected derived entities update.

## D — Search and multilingual generator

25. Rank distinct traveller problems with Search Console, source availability, external search evidence and commercial relevance; treat the current query sample as limited.
26. Build a reusable family manifest: intent, entity selection, template, language availability, parent owner, required evidence and publication gate.
27. Implement stable slug and canonical rules; map aliases, prevent collisions, preserve historical URLs.
28. Build static, accessible renderers with shared nearby-place lists, itinerary components and the B enquiry component.
29. Produce FR/EN content from the same structured evidence; validate locale copy and route parity; publish only when the translation is useful.
30. Generate reciprocal hreflang, crawlable navigation, internal related links and sitemap entries only for approved pages.
31. Reject thin duplicates, arbitrary combinatorial pages, stale core facts and search intent already served by another URL.
32. Generate and verify one substantive pilot family from actual data. Add a source record and prove automatic enrichment with no one-off route code.

## E — Interactive trip-planning tools

33. Define a shared tool input/output format with clear assumptions, date/time semantics, and progressive enhancement.
34. Build an itinerary planner for pace, trip length and family needs. Produce useful static starter itineraries and a printable/shareable output without personal details.
35. Add a car-free French Riviera guide with station/walk transfers, official schedule links and transparent stale-data fallback; no promise of live service.
36. Build a holiday budget calculator with distinct lodging tariffs, estimated transport/activity ranges, currency and assumptions. No fabricated total if tariff or dates are unknown.
37. Use the same normalized source data in tools and static landing pages. Cache and validate updates; keep interactive state out of indexable URLs.
38. Integrate contextual enquiry links into results without sending itinerary inputs or sensitive notes to analytics.
39. Test keyboard operation, small phones, no JS, timezone boundaries, missing data and performance. Compare rendered SEO content with and without JS.
40. Deliver one tool preview with all three bundled experiences or independent shippable slices; document real tests and scope gaps, not just mockups.

### Steps 33–37 delivery

| Step | Status | Evidence and limitations |
|---|---|---|
| 33 | Complete in preview | Versioned input/output contract, EUR integer cents, Antibes civil-date semantics, print and progressive enhancement documented in the tools README. |
| 34 | Complete in preview | FR/EN itinerary for one to three full days, pace and family preferences, optional date labels, three verified route cards, and print-to-PDF. No-JS starter plans and expired-evidence fallback included. |
| 35 | Live, reused | [PR #12](https://github.com/antibes-apart/apart/pull/12) already shipped the six FR/EN guide URLs. Parent independently verified their HTTP 200 responses, canonicals, alternates, localized enquiry paths and the 11-URL sitemap; no redeploy here. |
| 36 | Complete in preview | User-entered whole-stay costs in EUR. A known subtotal and complete total are separate; blank means unknown and explicit zero means none. No eligible, applicable tariff dataset was available for defaults. |
| 37 | Complete in preview | Shared typed route records, evidence checks and card rendering, deterministic committed snapshots, stale-evidence test, and noindex tools with no state URLs or transfer to enquiry. |

### Steps 38–40 release readiness

| Step | Status | Verification and next action |
|---|---|---|
| 38 | Verified in preview | The localized enquiry opens with empty controls and the expected URL. Tests allowed only GETs and saw no form payload or enquiry API request. The tool sends no referrer, date, budget or itinerary state. |
| 39 | Browser checks passed; manual device check pending | At 320, 390 and 1280 px, FR/EN keyboard journeys verified skip navigation, focused results, associated errors, responsive layout and useful no-JS content. Chromium accessibility-tree assertions cover roles, names, descriptions and live status. Cold-load emulation at 400 kbps down and 400 ms latency used about 31–35 KB uncompressed. A deliberately unavailable script leaves usable static content. Production performance and VoiceOver, NVDA or TalkBack announcements were not tested. |
| 40 | Refreshed preview delivered | The draft contains four existing tool routes, the unchanged live rail guides, screenshots and tagged sample PDFs with synthetic inputs. No new URL, merge, deployment, purchase or enquiry submission. |

The owner approved publishing PR #13 and requested the real-device VoiceOver check after launch. Use Safari on iPhone, turn on VoiceOver, open a localized tool from Home or About, navigate by swiping right and activate by double-tapping. Check announced form labels and result focus, Print/Imprimer, and a sample budget before navigating to the empty enquiry form without submitting.

## F — Production expansion

41. Score candidate cohorts by evidence, distinct intent, ability to refresh, language utility and enquiry relevance. Pick a small first cohort, not a page-count target.
42. Link tools, existing pages and families into a clear crawlable hierarchy. Validate no orphan URLs or commercial dead ends.
43. Release qualified FR/EN cohorts in grouped increments through the approved production workflow; verify exact live outputs, canonical, hreflang, sitemap and fallback.
44. Configure Apart-only Search Console checks, after approval if permissions require it; do not repeatedly submit sitemaps or request indexing.
45. Evaluate other languages and locations only against observed demand and reliable sources; do not translate low-value combinations.
46. Run one repeatability check with a new entity/updated fare and verify only relevant pages change. Document correction, removal and rollback paths.

### Steps 41–42 delivery

| Step | Status | Evidence |
|---|---|---|
| 41 | Complete in preview | Beach station choice 9/10, airport terminal with luggage 7/10, Monaco station exit 7/10. The first is a distinct decision inside the existing local car-free intent. Add a section on the existing EN/FR pages rather than a competing route. |
| 42 | Complete in preview | Home and About lead to the bilingual guide. It links to the localized planner, comparator and enquiry. The comparator links back to the new section. Current tool pages and production export are byte-identical. |

Preview anchors are `/guides/antibes-without-car.html#beach-stations` and `/fr/guides/antibes-sans-voiture.html#beach-stations`. The station and municipal sources were reviewed on 15 December 2026. Printed frequencies, times, distances, prices and step-free guarantees are outside the evidence report. The Dulys address applies to the area. The eligible municipal file identifies sections I and II separately and leaves section II toilets unreported. No physical path survey or new demand data. Step 43 received the owner’s approval and shipped the two sections in place. Confirm the custom-domain copies and refresh the official sources before the review window expires. The later operations trial is logged below and does not change this release.

### Steps 44–46 and preparation for 47/49

- **44 prepared.** The private operations kit validates the existing sitemap, canonical pairs, alternate links and cohort definitions. It includes day 7, 14 and 28 read-only gates for the existing Paris checkpoint. Search Console data collection remains pending under the existing access and schedule. No indexing or sitemap submission.
- **45 reviewed.** Keep current FR/EN scope. The Monaco station-exit question needs more precise official/on-site access evidence and a distinct search case before proposing a new page.
- **46 verified.** A synthetic Dulys I facilities withdrawal affected four localized guide pages. Stale station evidence showed the directions fallback on two, with zero URL changes. Rollback reproduced the deployed archive. Planner, calculator and contact files were unchanged.
- **47 and 49 prepared.** The offline checker and replay kit are saved privately for the owner. Recurring jobs, metrics reads and alerts are outside this batch.

## G — Continuous optimization

47. Read completed release cohorts after 7/14/28 days: coverage, impressions, clicks, qualified enquiries and measured lag; no causal claims without comparable samples.
48. Compare commercially distinct landing page and tool cohorts; fix high-friction mobile flows first. Experiment one change at a time only with interpretable traffic.
49. Automate Apart-only recurring source refresh, stale-fact checks, broken URLs, build regressions and executive alerts. Confirm schedules and pause on access, cost or repeated failure rather than retrying endlessly.
50. Update this plan with verified outcomes, cost/usage observations, priorities and the next complete Codex mission. Retire low-value output and scale pages/tools only where they help travellers and drive qualified direct demand.

## First dispatch

Use only a published Codex Cloud environment containing `antibes-apart/apart`. Start Mission A on a new feature branch from the current site baseline and supply this plan and [Search Console baseline](README.md) as input. Finish 01–09 in one session, open a preview PR when checks pass, and return exact handover evidence. Do not merge/deploy or use real contact details in testing. Persist progress after each mission. If the required environment is missing, keep the plan ready; do not use the unrelated environment or report a phantom launch.

**Execution log:** 14 Dec 2026 — Master plan drafted after repository write and Search Console read confirmed. No new site deployment or Codex mission launched during plan creation.

14 Dec 2026, 14:44 Paris — created a private Apart Antibes Cloud configuration containing only `antibes-apart/apart`; automated onboarding was still running. Project-only follow-up confirmed for 14:52 Paris. Mission A remains queued until the named environment is confirmed ready. No site deployment.

14 Dec 2026, 14:59 Paris — confirmed private environment published with only `antibes-apart/apart`, and Codex Cloud accepted the separate Mission A run (Standard speed, medium reasoning; platform selected GPT-6.2 Astra). No preview result yet; no live sends, merge or deployment authorized. Subsequent missions remain queued until verified handover and capacity check.

14 Dec 2026 — Mission A handover verified at PR #1 head `028f1a9b69f0fa17d68949048e432d99fb7eda30`: 4 independently replayed server test groups, 3 Chromium journeys from the worker on the preview, no real sends, no merge or deployment. Current live build remains unchanged. Live delivery requires a separately approved endpoint, recipient and credentials; the new server is a local simulator only. GitHub did not report this PR mergeable at this check; investigate before any later release rather than assuming it is ready to merge.

Mission B started in the same dedicated Apart Cloud configuration at Standard speed on GPT-6.2 Sol with medium reasoning, stacked on Mission A’s exact head. Reusable commercial components, aggregate fixture and safe release artifacts only; no main merge, new hosting deployment or production collection.

14 Dec 2026, 15:15 Paris — static SEO subset LIVE by approved PR #3, main `34b403a32a2dccdf159f692f2252c99636d1339e`, GitHub Pages [run 49306169785](https://github.com/antibes-apart/apart/actions/runs/49306169785) build and deploy green. Direct HTTPS 200 on Home, `/index.html`, About and Contact; root canonical for the alias, unique page titles, three existing sitemap locations. Existing email (with live CDN protection) and WhatsApp links remain. No form, server simulator, private docs or analytics were in the release. Mission A remains preview-only and Mission B's stack must be checked against this new main before any future main merge. No Search Console reindex request.

14 Dec 2026, 15:16 Paris — Mission B steps 10–16 delivered in draft PR #2 at `f4bc99f7641be3bf8c6edc9bc48590e8751beabd`, stacked on PR #1. Exact PR-only artifact CI [49306132639](https://github.com/antibes-apart/apart/actions/runs/49306132639) passed and produced artifact 16761602514. Agent verified the 27-file artifact locally; no public read-back of its earlier upload (HTTP 403). Existing live release PR #3 remains static-only. No live form or production changes from Mission B. Mission C authorized and started on clean Apart main using Sol medium, Standard; one Cloud task active.


14 Dec 2026 — Priority booking enquiry email is in [draft PR #5](https://github.com/antibes-apart/apart/pull/5) at `455177168bced7f627e95ba0bf3a63fc60da3190`, based on the approved static main `34b403a32a2dccdf159f692f2252c99636d1339e` and reconciled with tested Mission B `f4bc99f7641be3bf8c6edc9bc48590e8751beabd`. Verified locally with seven injected-binding Worker tests, the existing Python suite and three Chromium suites, Wrangler dry-run packaging, and a loopback rate-limit check. No account login, real send, merge, site release or new spend. The owner verifies the fixed Gmail destination, disables Email preview and completes the private inbox test before the opt-in Pages publication. Tourism stays in [PR #4](https://github.com/antibes-apart/apart/pull/4).

14 Dec 2026 — Sitewide contact shortcuts are in [draft PR #8](https://github.com/antibes-apart/apart/pull/8) at `09454ad571bbdb30e1e7c3a9c89948f6a56344f3`, based on `d7683726175aaa23e616eb0c6c707db39a567870`. Local Chromium checked the FR/EN form links, consent, keyboard use, the footer, a synthetic validation result, and the verified WhatsApp destination at 320, 390 and 1280 px. An Apart Facebook profile could not be verified. A separate review remains before publication.

14 Dec 2026 — [Draft PR #8](https://github.com/antibes-apart/apart/pull/8) now includes the owner-confirmed Facebook shortcut at `11b17ee9b63f1d0c4d0bed15b285e63db169cfce`. The supplied share URL is preserved because its canonical redirect could not be verified publicly. Local Chromium verified all three shortcuts on Home, About and Contact in FR and EN at 320, 390 and 1280 px, including keyboard navigation, link targets and the form and consent controls. Publication is pending review.

14 Dec 2026 — Initial Mission D culture preview (25–32) was recorded in [draft PR #11](https://github.com/antibes-apart/apart/pull/11) at `e18c252f9ef632a432b92df878bc43c0767b0d55`, stacked on Mission C `198aecb75400f08611c839d77c29ce2b558b728c` and incorporating Apart main `c25a5237c2192622bb07d44fe194e2feefcf6ccf`. The FR/EN noindex preview compares the Musée Picasso and two libraries using three eligible records. The public beaches comparison remains gated because the official XLSX returned HTTP 403 and Cloud could not verify its bytes or review the headings. There are zero newly indexable routes, and the final static Git archive matches the live baseline. Local validation covers 11 data-pipeline tests, eight guide tests, eight EN/FR Chromium journeys, replay stability and incremental evidence propagation. [Preview checks](https://github.com/antibes-apart/apart/actions/runs/49366822627) · [Reproduction and release gates](https://github.com/antibes-apart/apart/blob/e18c252f9ef632a432b92df878bc43c0767b0d55/_guides/MISSION-D.md). Next, obtain the verified workbook, review its column and status mapping, and review Mission C before retargeting D and considering publication. No deployment or paid services.

14 Dec 2026 — The intended Mission D public-beach comparator is now in [draft PR #11](https://github.com/antibes-apart/apart/pull/11) at `34bd3592464b4c65295abc07c9140a271d3a5498`, still based on Mission C `198aecb75400f08611c839d77c29ce2b558b728c`. The reviewing session independently verified the official Ville d’Antibes workbook and supplied its dated projection. The preview compares 18 explicitly public source entries grouped as seven Antibes and 11 Juan-les-Pins. The culture prototype is a test fixture. Cloud used the projection offline and has not replayed the workbook binary. The preview uses separate labels for chemical toilets and unreported fields, dated source attribution, and the existing bilingual enquiry link. Tests cover 11 pipeline groups, nine guide groups, eight Chromium journeys, replay and the unchanged static archive. [Exact-revision CI and preview](https://github.com/antibes-apart/apart/actions/runs/49368598431) · [Provenance and release gates](https://github.com/antibes-apart/apart/blob/34bd3592464b4c65295abc07c9140a271d3a5498/_guides/MISSION-D.md). Review PR #4 before retargeting or rebasing PR #11. The preview is noindex, no new routes are approved, and there was no deployment.

14 Dec 2026 — With scoped approval for the beach comparator, PR #4 merged first at `6bafe7ccd9fd659f25765091e344d2ab804e3fba`. Eleven Mission C tests passed and the rehearsed static archive was byte-identical. PR #11 was then rebased onto that commit, retargeted to main, and merged after [exact-head CI](https://github.com/antibes-apart/apart/actions/runs/49392746580) passed on `ffc5c0105e2048ba9ecd14fcc0aa8b921b92adc3`. Pages deployed the matching tree at `510b406f0eb16700dcbeb3d4159993d73b9fd4f2`. Exactly four production files changed: the two guide pages, About and the sitemap. Local checks verified 21 unit tests, 16 preview/release browser journeys, the two self-canonicals, reciprocal hreflang, only two added sitemap URLs, and the localized enquiry destination without submission. The Garoupe card clarifies Cap d’Antibes and preserves the workbook sector. Public HTTP and live document checks remain pending because this Cloud environment returned a proxy 403 for the guide host, and its public-fetch tool could not retrieve the new pages or sitemap. No site settings were changed. Verify both guide URLs and About, sitemap and enquiry navigation from an authorized public connection before closing the live check.

14 Dec 2026 — The car-free planning guide follow-on is in [draft PR #12](https://github.com/antibes-apart/apart/pull/12) at `da774968b4e656537be034a013a32fea49e6115d`, based on deployed main `510b406f0eb16700dcbeb3d4159993d73b9fd4f2`. The three FR/EN noindex pairs address local Antibes travel, choosing among four TER day trips, and the Nice Airport rail transfer with baggage. The first-party rail and airport pages were reviewed on 14 December. No schedules, journey durations, fixed pricing or access guarantees are reproduced. The candidate kept the Git static export and approved beach release byte-identical. Local checks covered 24 journeys from About, including the six no-JavaScript fallbacks, while blocking external requests and form submission. CI passed 26 unit checks and 40 browser journeys, verified reproducibility, and saved the six screenshots. [Passing CI run](https://github.com/antibes-apart/apart/actions/runs/49395728578) · [Preview ZIP](https://github.com/antibes-apart/apart/actions/runs/49395728578/artifacts/16811860549) · [Evidence and reproduction](https://github.com/antibes-apart/apart/blob/da774968b4e656537be034a013a32fea49e6115d/_guides/CAR-FREE.md). Review the three comparisons and refresh operator evidence if needed. No merge, deployment or indexing request.

14 Dec 2026 — Owner approved release of the six existing car-free guide URLs. [PR #12](https://github.com/antibes-apart/apart/pull/12) released the Antibes, TER day trip and Nice Airport pairs with root/About discovery, self-canonicals, reciprocal hreflang and exactly six new entries in the sole sitemap. The two public beach files are unchanged byte-for-byte. Release head `361d0d44ec9ca00d707d0f8777a0613997da5c5f` passed 27 unit tests and 64 browser journeys over release and preview output. The journeys reached the localized enquiry form without submission. The squash commit `7543d758f40185270dc8cfc9bc5f9ec9381ad316` has the exact same Git tree. Pages deployment `8549999673` succeeded. The Cloud proxy returned HTTP 403 on the custom domain, so public responses and cache propagation still need independent verification. Review the official route sources before rebuilding after their 120-day evidence window. [Release CI](https://github.com/antibes-apart/apart/actions/runs/49402256671) · [Pages run](https://github.com/antibes-apart/apart/actions/runs/49402651048)

14 Dec 2026 — Steps 33–37 are recorded in the Mission E section. [Draft PR #13](https://github.com/antibes-apart/apart/pull/13) is at `8a18ffc00601cd53c4d3890c3853ae28c02004ea`, based on deployed main `7543d758f40185270dc8cfc9bc5f9ec9381ad316`. The exact CI head passed 35 unit checks and 24 browser journeys, including print, three widths, both languages, no JavaScript and the existing enquiry links without submission. It verified deterministic previews, unchanged public archive, unchanged regenerated guides and unchanged sitemap. [CI run](https://github.com/antibes-apart/apart/actions/runs/49410891710) · [Preview and four screenshots](https://github.com/antibes-apart/apart/actions/runs/49410891710/artifacts/16818101425) · [Tool contract](https://github.com/antibes-apart/apart/blob/8a18ffc00601cd53c4d3890c3853ae28c02004ea/_tools/README.md). Reviewed in a static browser preview. No deployment, enquiry submission or new spend.

15 Dec 2026 — Release-readiness pass on [draft PR #13](https://github.com/antibes-apart/apart/pull/13) at `5c696ce44b0770cb1d78ab7924c892ba76453bfa`, reconciled against deployed main `7543d758f40185270dc8cfc9bc5f9ec9381ad316` and prior green preview `8a18ffc00601cd53c4d3890c3853ae28c02004ea`. [Exact CI](https://github.com/antibes-apart/apart/actions/runs/49476502092) passed 35 unit checks and 24 browser journeys plus stale, query and low-bandwidth checks. [Preview with screenshots and four sample PDFs](https://github.com/antibes-apart/apart/actions/runs/49476502092/artifacts/16848997327). Four local sample PDFs were tagged and had their result heading on page one. Both production archive and regenerated guides matched main byte-for-byte. Budget still uses visitor-entered amounts only. No new route URLs or deployment.

15 Dec 2026 — Published [PR #13](https://github.com/antibes-apart/apart/pull/13) after exact head `62de2f488121b3852d7b6f7be737b6dc1163dc88` passed 37 unit checks and 48 browser journeys on release and review output. The approved public delta adds four pages and three tool assets, Home/About discovery and four sitemap URLs (15 total). CI verified reciprocal FR/EN hreflang, self-canonicals, no unexpected tool requests, and unchanged existing guide and booking files. Squash `09f313438f1eb77f898b1c147c9d03ae574bf539` has the identical Git tree. GitHub Pages deployment `8561594145` succeeded. The Cloud network blocked direct access to the custom domain and the independent web reader could not retrieve its URLs. Live custom-domain HTTP/SEO, cache propagation, and device VoiceOver remain unverified. No enquiry was submitted or spend added. [Release CI](https://github.com/antibes-apart/apart/actions/runs/49498079892) · [Pages run](https://github.com/antibes-apart/apart/actions/runs/49498485941) · [Release evidence](https://github.com/antibes-apart/apart/actions/runs/49498079892/artifacts/16859066115).

15 Dec 2026 — Mission F steps 41–42 delivered in [draft PR #14](https://github.com/antibes-apart/apart/pull/14), head `441bb029a552efeafa819f7a7f7dcdd111ff6ade`, based on unchanged main `09f313438f1eb77f898b1c147c9d03ae574bf539`. [Exact CI](https://github.com/antibes-apart/apart/actions/runs/49502159899) passed 41 unit tests, eight browser journeys from Home/About and two no-JS stale-evidence fallbacks. The production Git archive and regenerated release are unchanged, and the preview-only facility update affects only the two localized station guide sections and their existing comparators. [Preview and screenshots](https://github.com/antibes-apart/apart/actions/runs/49502159899/artifacts/16860995815) · [Cohort scoring and source register](https://github.com/antibes-apart/apart/blob/441bb029a552efeafa819f7a7f7dcdd111ff6ade/_guides/BEACH-STATIONS.md). No new URLs, merge, deployment, spend or enquiry submission.

15 Dec 2026 — Published [PR #14](https://github.com/antibes-apart/apart/pull/14) at tested head `3d3fc8ff39a565e6fdfe0e8a876a956839f64db0` and squash commit `597adf852d29a86c44c6b116f7503b8aa8ffc7e6`. The trees match. [Exact release CI](https://github.com/antibes-apart/apart/actions/runs/49543059912) passed 42 unit checks, 16 browser journeys from Home/About and two JavaScript-disabled stale-data checks. Release canonicals and reciprocal FR/EN alternates are unchanged, and the production diff is limited to the two approved sections. Zero new page URLs. The sole sitemap retains 15 URLs. The comparator, planner, calculator and contact files are byte-identical. [Pages deployment](https://github.com/antibes-apart/apart/actions/runs/49543376791) succeeded as deployment `8567568200`. The Cloud proxy blocks the custom domain and the public web reader could not retrieve either guide or the sitemap. Public HTTP, cache propagation and live interactions remain unverified. [Release files and screenshots](https://github.com/antibes-apart/apart/actions/runs/49543059912/artifacts/16880528222). No enquiry submitted.

15 Dec 2026 — Private SEO operations kit completed against deployed `597adf852d29a86c44c6b116f7503b8aa8ffc7e6`. [PR #14 Pages run](https://github.com/antibes-apart/apart/actions/runs/49543376791), deployment `8567568200`, succeeded. Custom-domain verification remains separate and was not retried because the Cloud host is outside the enforced allowlist. The checked-in release represents 15 sitemap URLs including 12 localized routes, with the station improvement adding zero URLs. Seven checker regressions, eight FR/EN Home/About browser journeys and two no-JavaScript stale fallbacks passed. The versioned manifest, offline checker, provenance replay and rollback are in the private review package. No main change, deployment, account connection, metrics collection, enquiry or new spend.


## 2 Jan 2027 — Events 2027 immediate sprint (separate from recurring SEO)

- Preserve the Tuesday/Friday Search Console + DataForSEO schedule and existing 60-step plan. No Cook & Collect changes.
- [Private evidence and 120-step ledger](https://github.com/antibes-apart/seo-ops-private/blob/main/reports/apart/2027-01-02/events-2027-sprint.json) · [normalized clusters](https://github.com/antibes-apart/seo-ops-private/blob/c195975905b7a56f2637e90d3b20258d5e2345d5/reports/apart/2027-01-02/events-2027-clusters.json).
- [Draft PR #144](https://github.com/antibes-apart/apart/pull/144) updates 14 existing EN/FR guide URLs, with date-gated official evidence and editable enquiry dates for selected Cannes events. No new URLs; production approval remains separate.
- Search Console: 4 clicks / 288 impressions over 28 finalized days. Two DataForSEO rounds settled at $0.288 combined; round 3 has one recorded $0.018 request and one uncertain charge. Do not retry until billing is reconciled. No further paid calls.
- Coverage is partial: 90-day/device extraction and booking attribution are unavailable in the current workflow; broader clusters and production validation remain open. See ledger for precise statuses and source limitations.

- Approved #144 squash: [c34b3ab3138f542c9f47d553faa306dbd1fdbfb7](https://github.com/antibes-apart/apart/commit/c34b3ab3138f542c9f47d553faa306dbd1fdbfb7). [Native Pages render proof](https://github.com/antibes-apart/apart/actions/runs/53269926568) succeeded. Custom-domain HTTP remains unverified due to 403. Remaining research and uncertain DataForSEO billing are recorded in the private sprint ledger.

## Events 2027 follow-up review

- Static audit of the published #144 commit: 199/199 sitemap sources, no broken internal HTML links or orphan pages, 196 reciprocal hreflang pages and three root pages without alternates. This is not a custom-domain HTTP check.
- [Draft #145](https://github.com/antibes-apart/apart/pull/145) features the existing Cannes guide on Home, clarifies official accreditation and screenings, and renews scoped Monte-Carlo Rally sources through 16 January. [Exact-head CI](https://github.com/antibes-apart/apart/actions/runs/53271483626) passed 207 tests and rendered browser checks. No merge or deployment authorized for #145.
- The [private 120-step ledger](https://github.com/antibes-apart/seo-ops-private/blob/main/reports/apart/2027-01-02/events-2027-sprint.json) records remaining research, GSC limitations and unresolved provider billing. No extra paid calls; preserve the recurring schedule.

## 2 Jan 2027 — Approved publication batch

Owner approved publishing current passing Apart candidates. Squash merges and exact native Pages render proofs:
- [#142](https://github.com/antibes-apart/apart/pull/142): `0fe7770b972660d147f346a42234c5ecd3305b02`, [render proof](https://github.com/antibes-apart/apart/actions/runs/53272226445).
- [#141](https://github.com/antibes-apart/apart/pull/141): `1305865cb039a2c2ea81089b2021677a0309d675`, [render proof](https://github.com/antibes-apart/apart/actions/runs/53272663971).
- [#140](https://github.com/antibes-apart/apart/pull/140): `2c55791812b4d3ea0f26cf81ee88fca05b206e83`, [render proof](https://github.com/antibes-apart/apart/actions/runs/53272784507).
- [#121](https://github.com/antibes-apart/apart/pull/121): `e680031b794ca75faad4f1b2a04d943d6f4848c0`, [render proof](https://github.com/antibes-apart/apart/actions/runs/53273011121).
- [#145](https://github.com/antibes-apart/apart/pull/145): `b8bb6ebb4fdb242c019a8401d3344a96fc5137b7`, [render proof](https://github.com/antibes-apart/apart/actions/runs/53273289854).
- [#122](https://github.com/antibes-apart/apart/pull/122): `258736eb4f80b4e0b3e829f53de8ee8c61756d69`, [render proof](https://github.com/antibes-apart/apart/actions/runs/53273770144).

Remaining old preview PRs are superseded or conflicted; do not merge them as a batch. No paid API calls or recurring SEO schedule changes. The [120-step ledger](https://github.com/antibes-apart/seo-ops-private/blob/main/reports/apart/2027-01-02/events-2027-sprint.json) remains partially open.


## 2 Jan 2027 — Events 2027 partial-step follow-up

- Published [#146](https://github.com/antibes-apart/apart/pull/146), squash `7bb7fe199193b5ec7e1def9e0710c6a702b29090`. Existing EN/FR guides now distinguish Menton and Mandelieu parade choices, winter stay options, Villefranche harbour event and Cannes accommodation cautions. [Exact-head CI](https://github.com/antibes-apart/apart/actions/runs/53276128605): 213 guide tests and rendered browser checks passed. [Native render proof](https://github.com/antibes-apart/apart/actions/runs/53276372464) verified.
- Published [#147](https://github.com/antibes-apart/apart/pull/147), squash `770bc9d775cd66ec287fc6f09f97ea27f32083f8`: separate on-demand read-only event GSC audit, no change to recurring Tuesday/Friday workflows. [GSC run](https://github.com/antibes-apart/apart/actions/runs/53276734107) stored 7/28/90-day event-guide rows privately. One visible row per window; missing rows do not imply zero demand. [Native render proof](https://github.com/antibes-apart/apart/actions/runs/53276706403) verified.
- [Free provider reconciliation](https://github.com/antibes-apart/apart/actions/runs/53277013475) corroborated one $0.018 R3 task. The next task had no provider record; exact charge remains unknown. Known cycle $0.306, reserved $0.432, no paid retry.
- [120-step ledger](https://github.com/antibes-apart/seo-ops-private/blob/main/reports/apart/2027-01-02/events-2027-sprint.json): 95 scoped checks complete, 11 partial, 14 pending. Of the prior 52 partial steps, 41 now have scoped completion evidence. The remaining items require historical/dated transit, market/competitor, billing or attribution evidence. No new paid API calls or recurring schedule changes.


## 2 Jan 2027 — Historical audit and return guidance

- [#148](https://github.com/antibes-apart/apart/pull/148) squash `c1fc9b6257d76f2f342e8562247644f0caee0990` extends the on-demand GSC audit to the available retention window and adds the official Nice night-train notice to the existing EN/FR guide. [CI](https://github.com/antibes-apart/apart/actions/runs/53277712008) and [native render proof](https://github.com/antibes-apart/apart/actions/runs/53277969031) passed.
- [History run](https://github.com/antibes-apart/apart/actions/runs/53277981186) stored filtered event-guide history 3 Sep 2025–29 Dec 2026 privately, with one visible row, no row-limit truncation. This does not establish zero demand for omitted queries.
- Updated [120-step ledger](https://github.com/antibes-apart/seo-ops-private/blob/main/reports/apart/2027-01-02/events-2027-sprint.json): 98 scoped checks complete, 8 partial, 14 pending. Of the prior 52 partial steps, 44 now have scoped completion evidence. Remaining: 40, 41, 42, 79, 81, 84, 85, 106. No new paid requests; recurring schedules unchanged.
