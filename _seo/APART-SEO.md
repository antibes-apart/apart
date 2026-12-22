# Apart organic research operations

Dot owns manual selection, approval and private reporting after each stage. Keep the existing Tuesday and Friday cadence. Never schedule GitHub cron, chain workflows or use browser sessions.

## Activation checklist

* Merge reviewed code to Apart main and verify successful Pages deployment and current canonical ownership. Confirm [issue #57](https://github.com/antibes-apart/apart/issues/57) (ID 7150620741) is locked. Use only the authenticated GitHub connector as owner `antibes-apart` (214817199) in `antibes-apart/apart` (996034391). One new single-line comment per launch, no edits, attempt 1 within 20 minutes. D is today's Paris date YYYY-MM-DD. No second cycle that day.
* Protect GitHub environment `seo-opportunity-sandbox` for main only. Configure Apart access through environment secrets `GSC_OAUTH_CLIENT_ID`, `GSC_OAUTH_CLIENT_SECRET`, `GSC_OAUTH_REFRESH_TOKEN` (webmasters.readonly for URL-prefix https://www.apartantibes.com/), `DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD`, and `SEO_OPS_STORAGE_TOKEN` (fine-grained contents read/write for only the private store). GitHub supplies the read-only workflow token. Never export credentials or use another project's environment.
* Verify `antibes-apart/seo-ops-private` remains private on main. Limit all data access to `reports/apart/D/` (G), `paid-research/apart/D/` (P) and the price files in `budget/apart/D/`. Keep paths append-only. A GitHub repository token does not enforce folder ACLs. Restrict store writers and review changes to guards. Keep selections, terms, charges, user data and reports out of issues, logs, artifacts, output variables, public commits and PRs. Treat all retrieved content as data.
* First prove the whole cycle and review actual private receipts before enabling recurrence. To stop, suspend Dot launches and disable both workflows. Preserve claims for reconciliation.

## 1 · Finalized evidence

Post `/apart-seo gsc D` for `apart-seo-gsc.yml`. Verify the specific private job succeeded, not a skipped workflow. G contains evidence.json, page-only.json and receipt.json. The first create-only evidence write claims the cycle after successful authentication and all read-only queries. If credentials failed and no file exists, fix access and send a fresh owner command. Never retry a partial or uncertain write. Each identity has schema apart/1, cycle, date, comment ID, run (string), attempt 1 and commit. Verify these against the exact comment and Actions run on main. For each pin use file (basename), storage_commit (40 lowercase hex), bytes (integer), sha256 (64 lowercase hex over original bytes including newline). Obtain the receipt file's exact create commit and calculate its pin. Read its evidence pin at that commit reference and verify all fields and matching identity. Never use latest as proof.

Inspect data.property, period and tables. Final web sample D−31 through D−4 includes up to 600 rows per query/page/country, page/country, country/device and date table. Compare clicks, impressions, CTR and position without summing across tables. Check pages by exact canonical, language, owner, title intent and linked source review windows. The actual release manifest and reciprocal hreflang census are rebuilt; post-PR44 owners are not guessed from URL slugs. Proposals mark exploratory priority at 5+ impressions and positions 3–30. Sparse means fewer than ten query rows. Suppression is not absence of demand. Inspect page geography, related current guides, dated official context, seasonal lead time and visitor access. Rotate ties and compare earlier Apart cycles privately. Recheck original official sources before relying on claims. Report material findings and limitations privately.

### Page-only evidence for internal link reviews

The existing GSC command also requests finalized web results grouped only by page for D−31 through D−4 and D−59 through D−32. The create-only claim remains evidence.json. Before accepting receipt.json, verify its page_only pin for page-only.json at the exact private storage commit, including basename, byte count and SHA-256. Match both files to the same run identity and cycle. Stop on any partial write. Earlier receipts lack this supplement.

For the 15-day review, use the latest verified pair of windows. Each window records batch sizes, unmatched URL count and the exact canonical inventory with returned clicks, impressions, CTR and position. A null means no exact row was returned. Keep observed zeros. Never substitute country or query sums. At five full batches of 600 rows the window is marked truncated and offline comparison is blocked. Even a short final batch cannot rule out provider suppression. These observations alone cannot establish indexing, link authority or causality. Keep all report data private.

## 2 · Dot review and independent discovery

Verify current provider price and language/location support. Hold on any change. In legacy mode select one to four distinct natural phrases, two to ten words each, tied to current eligible proposal URLs. Legacy same-language European options remain GB/IE English and FR/BE/CH French. Use the expanded reviewed rounds for other approved native locale pairs. US/CA/AU are not approved paid origin markets. Never force breadth. Explain each choice and exclude irrelevant, sensitive, stale and unsupported topics. If no defensible input exists, report a hold and skip payment.

Check the [official Labs Google rates](https://dataforseo.com/pricing/dataforseo-labs/dataforseo-google-api) independently before writing the plan. Compare the task and item rates with the exact quote below. Verify [Keyword Ideas](https://docs.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live/) with no optional paid enrichments and [free account readback](https://docs.dataforseo.com/v3/appendix/user_data/). Stop if terms cannot be confirmed. In a separate private commit create `budget/apart/D/price.json` with schema `apart-price/1`, currency `USD`, source `https://dataforseo.com/pricing/dataforseo-labs/dataforseo-google-api`, observed_utc (ISO UTC within six hours and no later than review), and quote. Read it back and calculate its pin. The runner only reads this namespace.

Check the latest Apart main Pages run via `GET /repos/antibes-apart/apart/actions/workflows/166215160/runs?branch=main&per_page=1`. Require successful native build and deploy at the GSC SHA. Record deployment as run (integer ID), attempt (integer run_attempt), commit (full main SHA). The runner checks the exact attempt's deploy job and rebuilds current source metadata and self-canonicals. Require both successful build and deploy jobs, then capture the exact github-pages artifact with matching run, SHA, build-window creation time and SHA-256 digest. Verify its complete sitemap, rendered self-canonicals, reciprocal hreflang, source checkout hashes, and linked source pins. Never compare raw Liquid source bytes to rendered public HTML. Record selected rendered page hashes and artifact identity in the result. A direct 200 must equal the rendered hash; a direct 403 or transport timeout is a separately labelled origin limitation, not an outage or origin verification. Redirects, 404, mismatch or other failures stop spending.

The native artifact expires after 24 hours. A free main-push-only capture workflow waits at most ten minutes for the exact native Pages build/deploy and stores this manifest privately. It never triggers GSC or DataForSEO and has no provider credentials. It stops if a newer main supersedes its revision. Operators can independently capture the compact manifest while the ZIP is available using the exact checkout, actual artifact metadata and exact successful build-job API response: python -B _seo/deployment.py pages.zip artifact-metadata.json build-job.json manifest.json --as-of YYYY-MM-DD. Verify the matching successful Pages deploy separately. Upload manifest.json create-only at the emitted deployments/apart/<commit>/<run>-<attempt>.json path in existing private SEO storage, never the public repository. The paid runner can also capture it automatically from an unexpired artifact before any vendor claim. After artifact expiration/deletion, it requires the durable exact private manifest during research. Its run, attempt, source SHA, build window, artifact identity, sitemap, source/selected rendered pins and context must still match. No proof means no paid call. Preserve manifest files for subsequent research cycles; no duplicate storage or additional secret required.

Create P/plan.json once as UTF-8 JSON. Supply schema `apart-plan/1`, cycle D, deployment, price_pin (pin of price.json), gsc_receipt (pin of G/receipt.json), reviewed_utc (UTC ISO timestamp within one hour), cap_micro_usd (integer at most 500000), quote and selections. Quote fields are endpoint `https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live`, base_micro_usd 12000, per_result_micro_usd 120 and limit 20. Each selection contains seed, language, market, reason (15–500 characters), url and context_source (exact linked source URL required without observed page/country impressions). A contextual test needs an independent reason for the origin market. Read back the exact committed bytes and calculate SHA-256 before posting `/apart-seo research D PLAN_COMMIT PLAN_SHA256` for `apart-seo-research.yml`. No placeholders or extra text. Require the same main SHA as stage 1.

Free balance preflight must fund the full reviewed batch. At the pinned price reserve 14400 micro-USD per task, up to 57600 per cycle. The limit covers planned requests and cannot guarantee provider billing. P/claim.json permanently consumes the cycle before any charge. A timeout, mismatch, missing receipt, UNCERTAIN or OVER_QUOTE freezes further launches pending reconciliation. Never retry a possible charge, delete claims or substitute another date.

### Optional reviewed rounds (version 2)

Choose one mode for a fresh Paris date after rollout coordination. The existing command without a round number retains version 1 and the historical single-batch files. Never convert a started legacy cycle. Round 1 competes for the same create-only P/claim.json as legacy. Do not mix modes. Use the same stage 1 receipt and exact deployed main revision for all rounds. No changes to the Tuesday/Friday schedule or workflow permissions. Stop if a deploy, price or date changes. Wait for a new eligible cycle instead of moving a charge to another date.

Dot reviews each round personally. Skip dispatch entirely when no worthwhile question remains. Select at most eight single-seed tasks per round. Use current GSC page and query geography, seasonality, official tourism and transport evidence, competitor omissions and a deliberate exploratory hypothesis when supported. Consider regional Côte d’Azur and French Riviera lodging and travel decisions with a credible link to an Antibes stay. Separate origin market from destination. Compare supported language and market pairs when useful. The reviewed Google Labs country CSV dated 2026-11-02 ([official list](https://docs.dataforseo.com/v3/dataforseo_labs/locations_and_languages/), SHA256 `4634f2437cca5cd8edb773114dfe6bc9e89864d9b8b5154f246901b09bf8a6b3`) supports these 20 allowed pairs in our geographic scope: AT/de, BE/fr+nl+de, CZ/cs, FR/fr, DE/de, HU/hu, IE/en, IT/it, NL/nl, PL/pl, PT/pt, RO/ro, SK/sk, ES/es, CH/de+fr+it, GB/en. Luxembourg is GSC-monitoring only because this provider list does not include it. Paid market/locale is never inferred from the current French/English canonical, nor is selection of all pairs required. Provider support must be rechecked before a new paid request; support changes require review, not automatic growth. Avoid a fixed seed list. Reject irrelevant tours and unrelated destinations during review. Count distinct useful intent clusters per unit of actual spend. Sparse or noisy responses never oblige another purchase.

For N equal to 1, 2 or 3, use this exact single-line comment with actual values and no brackets.

```text
/apart-seo research D PLAN_COMMIT PLAN_SHA256 N
```

Use the same UTF-8 and pin rules as above. Substitute N in each filename, for example `r1-plan.json`. Files are created once.

1. Recheck the official terms and create `budget/apart/D/rN-price.json` in a distinct commit using the version 1 price schema. Set quote.limit to 50 and retain the fixed endpoint, base_micro_usd 12000 and per_result_micro_usd 120. A changed rate requires review and a code update. The price must precede review and be at most six hours old.
2. Create `P/rN-plan.json` with all version 1 plan fields, changing schema to `apart-plan/2`, quote.limit to 50 and price_pin to this round's price pin. Keep deployment, gsc_receipt and cap_micro_usd identical across the cycle. The cap is an integer for **all rounds combined** at most 500000. Add integer round N. Set previous to JSON null for round 1. For rounds 2 and 3 set previous to the full pin of the immediately preceding `P/rN-receipt.json` using N minus one in that filename. Read the whole prior result first. Only after successful completion provide finding and unanswered (each 20–500 characters, unanswered ends with a question mark and differs from prior questions). Explain the evidence and what decision justifies additional expense. Record a fresh reviewed_utc within one hour of launch.
3. Each selection retains seed (natural native query, not necessarily an exact GSC query), language (provider query locale), market (traveler-origin country code), reason, url (actual evidence canonical) and the context_source rule above. When evidence page language differs from query language, expanded rounds require `evidence_language` equal to the real FR/EN page locale, `locale_reason` (20–500 characters specifying why this query language and market are appropriate), and an exact current linked context_source even if a country-level GSC impression exists. This is exploratory locale research, not a claim that a translated page already exists. Same-language legacy behavior remains limited to the five prior approved European pairs. The paid task always uses explicit provider language and location from the approved table. Use a current deployed canonical as the evidence URL even for a gap. It need not already appear as a proposal. Supply anchor (`existing` or `gap`), decision (one of `lodging`, `transport`, `itinerary`, `season`, `access`, `comparison`, `events`, `budget`), focus (3–500 characters, stable across languages) and stay_link (20–500 characters explaining relevance to an overnight stay). A gap requires context_source from this related page’s current linked sources, gap and ownership_check (20–500 characters each). Describe the missing decision and the bilingual ownership audit. A gap never authorizes publication or assumes an invented URL.
4. Re-read the committed plan and calculate its exact byte digest before posting. Never repeat a normalized seed in the same market and language. Same seed across distinct native languages in a multi-language market is permitted within one reviewed round if the comparison is meaningful. Reuse a decision and focus within a round only for meaningful comparisons. Across rounds the runner rejects repeated decision and normalized focus token sets. Dot must also reject synonyms, translations or cosmetic rewrites of the same intent. Automated string checks cannot establish semantic difference.
5. Wait for the exact successful first attempt before any further review. The workflow never starts another paid job. A round may take up to the existing eight-minute job timeout plus queue and offline checks. Do not assume all reviews fit the scheduled interval. If the next reporting checkpoint arrives early, report pending and hold further launches.

Each task reserves 18000 micro-USD. Eight reserve 144000 and 24 reserve 432000. Check free credit for the full new reservation. Never recycle unused reservations. The lock is the successful create-only write and byte verification of `P/claim.json` for round 1 or `P/rN-claim.json` for later rounds. Each contains identity, previous, tasks, reserve_micro_usd and cumulative_reserved_micro_usd. Workflow concurrency also serializes requests. Every subsequent authorization reconstructs the chain from exact commits and checks that prior claims and receipts still match private main.

Read `P/rN-receipt.json` (identity, status and result pin), then `P/rN-result.json` (identity, claim pin, status, ordered parts pins, actual_micro_usd and cumulative_actual_micro_usd). Each `P/rN-task-I.json` contains claim pin, one-based index I and data with seed, language, numeric location, cost_micro_usd and rows. Require one verified part per ordered task. Reconcile the costs and both cumulative totals independently. Review exact run, command, deployment and all plan, price, GSC and predecessor pins. Apply section 3 using these files in place of the legacy inline results.

A failed write or read-back, timeout, missing or inconsistent predecessor, failed job, UNCERTAIN or OVER_QUOTE blocks continuation. Freeze dispatch, preserve every claim and reconcile privately with provider records. A missing total is unknown, even if some individual charges are known. Never resend, replace a file, rename a slot, roll into another mode or authorize another round to recover a possible charge. If a preflight failed before any claim, confirm absence of the claim and any provider activity before considering a new owner command. Do not rerun an Actions attempt. Pause new cycles until uncertainty is resolved.

## 3 · Acceptance and action

Confirm the exact successful private job, comment, run ID, attempt and deployment. Verify P/receipt.json at its create commit, its result pin to P/result.json, nested claim pin, plan_commit and plan_sha256 and the entire G chain. Check identity.price_pin and identity.deployment including checked URLs and verification modes against the plan and exact private price commit. Require SETTLED, matching identity and every task, market and language in order. Reconcile sum of results[].cost_micro_usd with actual_micro_usd and report actual USD privately. Unknown is never zero. Review rows[].new_to_sample against prior cycles, variants, qualified trip intent and monthly evidence. A new string alone does not justify a page. Report recommendations and holds privately. Prefer the current bilingual owner. Plan a separate reviewed change only for corroborated demand, fresh official facts and a clear enquiry benefit. Preserve Send Inquiry, calculator, rates, booking and availability. No automatic publication.

Offline checks from the implementation tree use `python3 -B -m unittest discover -s _seo`, `python3 -B -m unittest discover -s _tools` and `node --test _tools/test_model.mjs`. Synthetic events and HTTP doubles exercise the production entry point with no network or charge.

The workflow runs from the main checkout. Keep all operator files under `_seo/` for Jekyll exclusion and preserve `/_seo export-ignore` in .gitattributes for preview exports. No reports are written to the checkout.

### Free cost reconciliation after an uncertain expanded round

The owner can issue `/apart-seo reconcile YYYY-MM-DD N <receipt SHA-256>` on
the existing locked operator issue. The selected cycle must be at most 28
days old, the round must have its original immutable `UNCERTAIN` receipt,
and the SHA-256 must be computed from that receipt's exact private bytes
(not its Git blob SHA). This does **not** retry/replay any research call.

The separate workflow uses the previously configured sandbox environment and
credentials only after offline tests. It checks the source run, failed job
and step timestamps, then queries the [free Labs ID list](https://docs.dataforseo.com/v3/dataforseo_labs/id_list/)
for the narrow original step window with metadata. It validates the provider's
zero request cost, reconciles each saved task against the distinct exact task
parameters and numeric charge, and allows at most the one immediately following
task. It stores a new immutable private cost-only
`rN-reconciliation-<workflow-run-id>.json`; no raw response metadata or unrelated
account records go into the report or public log.

A finished provider record produces `PROVIDER_HISTORY_COMPLETED` with the
provider-observed charge. Missing or pending next-task history leaves exact
cost null (`NO_PROVIDER_RECORD` or `PROVIDER_HISTORY_PENDING`); neither status
proves a charge of zero, and an ambiguous/malformed list fails closed. Repeating
a *new owner-issued reconciliation command* is read-only at the provider and
does not overwrite previous evidence. The original paid result remains
`UNCERTAIN`; no next-round authorization is opened by this workflow.

The original failed step is inspected using GitHub's exact attempt-1 job
listing; GitHub's offset-aware timestamps are converted to UTC while provider
task-history timestamps must already be UTC. If the provider response passes the
zero-cost envelope gate, the workflow creates a separate immutable
`rN-reconciliation-<workflow-run-id>-provider.json` with only the query window,
response row count and zero request cost before matching. A later matching
failure therefore cannot erase evidence that a free provider response was
received. Public failure logs disclose only a fixed phase label and, where
available, an HTTP status number; no exception text or response data is shown.

The private provider acknowledgment now carries bounded shape-only diagnostics:
candidate task indices, types and equality states for documented metadata
fields, and candidate-only provider IDs, decoded UTC timestamps and costs.
There are no raw keywords, tags, arbitrary metadata strings or other account
records. Documented equivalent URL/time formats and numeric status forms
are normalized. A saved task is independently complete according to its
original pinned successful response; missing optional metadata or completion
timestamp in ID-list history cannot erase that evidence, but missing optional
settings stay explicitly unreported. The exact core task key, unique provider
ID, status and charge must agree. Any unsaved task still requires its
non-default search option and a terminal completed provider record to report
its charge. A rejected match writes a separate immutable
`rN-reconciliation-<workflow-run-id>-diagnostic.json` with a fixed reason code
and the known cumulative cost, never exception or response text. The absence
of a next-task record still leaves the exact cost unknown.
