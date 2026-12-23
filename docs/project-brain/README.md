# Apart Antibes — Project Brain

Status: kickoff and public baseline, 14 December 2026. Working plan; not deployable site content.
Repository: [antibes-apart/apart](https://github.com/antibes-apart/apart). Site: [www.apartantibes.com](https://www.apartantibes.com/). Goal: qualified organic traffic and more direct booking enquiries.

## Verified baseline

- Repository root `CNAME` matches the live `www.apartantibes.com` domain. Existing site is static HTML/CSS/JavaScript.
- The current sitemap lists 3 canonical candidates: home, About and Contact. Robots allows crawling and references it. The existing verified Search Console property is the `https://www.apartantibes.com/` URL-prefix property; no new property is needed for this host. See the baseline below.
- Existing Contact page links to WhatsApp and email; it does not contain a structured enquiry form. Current tariff information is not a live availability calendar.

## Kickoff baseline and acceptance

The permanent execution queue is [MASTER-PLAN.md](MASTER-PLAN.md), which supersedes this short kickoff overview.

| Step | Work | Acceptance |
|---|---|---|
| 1 | Pin the deployment path, inventory canonical routes and audit mobile/technical baseline | Verify real deploy ownership, response and redirect behavior, canonical, sitemap, navigation and existing contact fallback |
| 2 | Read Search Console for the current host — DONE | Existing URL-prefix property, sitemap, indexation totals and Web baseline verified. No sitemap resubmission |
| 3 | Preview Enquire to Book | Dates, guests and email; enquiry only, no booking promise, date availability, payment, or unnecessary information. Verify bad input, spam protection, successful delivery in a safe test, mobile accessibility, and existing contact links |
| 4 | Research direct-booking searches and build a sourced destination dataset | Each fact has a source, date and usage rights. Prefer official transport, destination and public-service sources; no invented walking durations, opening hours or booking claims |
| 5 | Preview a limited FR/EN programmatic cohort | Compare distinct traveller questions such as visiting without a car and family stays. Publish only verified helpful pages with a different search intent; locale alternates and internal navigation are tested |
| 6 | Integrate the commercial component in shared templates | Every eligible page leads to a genuine enquiry, clearly labelled. No availability signals based on the tariff list |
| 7 | Grouped releases and follow-through | Targeted tests at each change, full checks at release, verify production and measure Search Console and attributable enquiries separately |

## Independent operation

Use only this repository in the proposed Apart Antibes Codex Cloud environment. Set up separate worktree/branch, tests, production controls, secrets and a clearly scoped Search Console property. No environment provisioning or usage-consuming Codex task has been run. Codex Cloud is the primary Apart Antibes implementation agent for complete feature missions, with Dot supervising strategy, evidence and acceptance. The shared account allowance still applies; lightweight read-only work can proceed directly. Preserve Cook & Collect's existing methodology and schedules. Never write secrets, raw enquiries, search-console exports, private contacts or booking data into this public repository.

At session start read this index, verify current repo/production state and continue the first executable step. Keep separate Markdown files for decisions, verified metrics and execution logs as work warrants. Commit evidence with implementation; no main merge just to persist docs. No new spend or production publication without the agreed workflow.

**Next:** check live `/index.html` versus `/`, then prepare canonical and internal-link fixes in preview. Keep enquiry form preview independent of any ranking effect.

## Search Console baseline, 14 December 2026

- Web Search, 13 September–12 December 2026: 0 clicks, 78 impressions, 0% CTR, average position 35.4. The visible query `apartment antibes` accounted for 33 impressions; volume is too small to extrapolate sales or traffic gains.
- Page indexing report dated 11 December: 3 indexed URLs and one non-indexed URL, `/index.html`, with reason “Duplicate without user-selected canonical”; Google crawled that duplicate on 6 December. These totals do not independently identify every indexed URL.
- `/sitemap.xml`: Success, 3 discovered pages; reported last read 28 December 2025. No resubmission or indexing request. Confirm URL routing/canonicals before deployment and track the same property after releases.

## Post-150 candidate execution

- [Cagnes museum decision, draft #107](POST-150-CANDIDATE-CAGNES.md) — December 23, 2026: independent existing-owner improvement; exact CI and scoped publication approval remain required.

- [Five-day cultural itinerary calendar, draft #108](POST-150-CANDIDATE-CULTURAL-CALENDAR.md) — December 23, 2026: independent existing-owner decision, exact CI and scoped publication approval remain required.
