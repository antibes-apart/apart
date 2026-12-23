# Offline cohort measurement

This script is intentionally not an Actions workflow or an API request. It joins exact finalized Search Console evidence already acquired by the existing Apart operator workflow to the current canonical inventory. It neither changes the paid research plan nor starts or reschedules a run.

Before use, verify the existing private receipt, exact evidence storage commit and evidence byte digest against the authenticated workflow. Do not copy the report into the public checkout. From the checked-out release:

```sh
python3 -B _guides/canonical_inventory.py . /private/current-canonical-inventory.csv --as-of YYYY-MM-DD
sha256sum /private/current-canonical-inventory.csv
python3 -B _seo/measure_cohorts.py \
  --inventory /private/current-canonical-inventory.csv \
  --inventory-sha256 INVENTORY_SHA256 \
  --evidence /private/evidence.json \
  --receipt /private/receipt.json \
  --output /private/cohort-measurement.json
```

The canonical inventory is produced from actual selected release families, not guessed routes. It separates the original publication cohort, NEXT-60 editorial enrichment, NEXT-60 contextual link changes, and later Followup-50 cohorts. A route can belong to more than one type of cohort. The measurement requires exact sitemap membership and refuses mismatched evidence bytes or identity. Output is a new local file outside the public checkout with mode 0600; use a protected folder and share aggregates only in the approved private reporting location.

Interpret the tables separately:

- The date table describes observed site-wide totals; the page-country and query-page-country tables describe only their returned rows. Do not sum those totals together or fill omitted rows with zero. Aggregated position is weighted by impressions within that table.
- Page-device data was not acquired by the existing workflow. Country-device is site-wide only.
- An absent page or query row means the current evidence does not establish a value. Even an untruncated result can omit anonymous queries. Indexation, enquiries, and orders are not measured by this script.
- A pre-publication finalized period is a baseline, not a result of a later release. Preserve separately pinned reports, and compare equivalent finalized periods once sufficient post-release data exists. The script does not infer a ranking lift or assign conversion attribution.

For a receipt with a verified page_only pin, add both `--page-only /private/page-only.json` and `--page-storage-commit EXACT_PRIVATE_COMMIT` to the same command. Verify the receipt against its authenticated create commit first. Offline checks cannot establish remote provenance. The output adds page_only.current and page_only.previous per canonical, plus window coverage and the source pin. Missing rows remain null. Truncation blocks this import. Omit both options to retain the historical dimensional report.

## Fifteen-day internal-link review (offline shortlist, not a workflow)

Use the page-only supplement and exact receipt from the existing authorized cycle, not query/page/country rows in its place. With the verified inventory and exact source checkout:

```sh
python3 -B _seo/link_review.py \
  --inventory /private/current-canonical-inventory.csv --inventory-sha256 INVENTORY_SHA256 \
  --receipt /private/receipt.json --evidence /private/evidence.json \
  --page-only /private/page-only.json --page-storage-commit EXACT_PRIVATE_COMMIT \
  --as-of YYYY-MM-DD --output /private/link-review.json
```

The input byte pin, receipt identity, finalized adjacent 28-day windows and canonical inventory/sitemap are validated through the existing measurement adapter. For a legacy receipt without a page-only pin, omit the inventory and page-only arguments; it returns `page-only-evidence-unavailable` with null coverage and no ranked pages, rather than misusing the old dimensional rows. A receipt with a supplement pin cannot silently omit that file. No network or provider activity is triggered and the output is create-only, mode 0600, outside the public checkout.

Rank at most ten observed current pages with actual positive clicks, and at most fifteen weak pages with position 8–30 inclusive and at least five observed impressions. Five is a conservative screening floor, not statistical significance; there is no quota to fill. Missing, suppressed and unreturned rows are unknown, not zero. Prior period observations remain separate and missing prior values null. A positive authority signal from home or another protected route may be reported but never becomes an editorial link proposal. Only distinct same-language guide owners with shared registered concepts, exact unchanged source-page byte pins, and current scoped official-source evidence qualify as provisional pairs. Existing literal links in committed source HTML are excluded. At most three donors per target. The output deliberately leaves anchor, placement and draft sentence null: the operator must confirm actual current rendered HTML, existing dynamic links, topical relevance, source expiry and read the actual passage before proposing a descriptive anchor and one contextual sentence. No automatic editing, new URL, scheduling, sitemap submission or attribution. If no qualifying sample exists, wait for the next authorized finalized evidence; do not pad results.

Synthetic tests cover null/suppressed rows, legacy receipts, threshold and cap behavior, exact current owner/source bytes, expiry, duplicate literal-link avoidance, cross-language/owner and protected exclusions, and incomplete page-window rejection. The existing page-only operator fixture also exercises the exact private receipt/CLI join. This is a private review aid, not a measured improvement or authority claim. Run once with an appropriate existing consented review cadence; no extra GSC or DataForSEO requests.


## Deployment delta and time-dependent rendering (offline)

Compare two previously captured exact private Pages render proofs using their independently verified commit, attempt, run and byte digest. This is separate from GSC measurement and does not issue network requests, renew sources, change pages or start workflows.

```sh
python3 -B _seo/compare_deployments.py \
  --before /private/previous-render.json --before-sha256 PREVIOUS_SHA256 \
  --before-commit PREVIOUS_MAIN_COMMIT --before-run PREVIOUS_RUN --before-attempt PREVIOUS_ATTEMPT \
  --after /private/current-render.json --after-sha256 CURRENT_SHA256 \
  --after-commit CURRENT_MAIN_COMMIT --after-run CURRENT_RUN --after-attempt CURRENT_ATTEMPT \
  --output /private/deployment-delta.json
```

Obtain the two manifests only from the approved private deployment capture and verify the corresponding successful native Pages run/build/artifact and storage provenance before trusting the pins. Offline checks validate exact bytes, identity, manifest schema, artifact/build ordering, canonical inventory and locale/source metadata; they cannot establish remote provenance independently. Output is create-only mode 0600 outside this public checkout.

Interpret categories separately: added/removed canonical, source-changed (with rendered changes reported independently), render-only (same committed source hash but different rendered bytes), metadata-only, and unchanged. Render-only is **not** an automatic source-expiry diagnosis; examine dates, approved renderer and exact source validity separately. A same-source deployment can change the rendered site when the Paris day crosses an existing expiry boundary. Distinguish exact deployment proof from current origin response, protected-feature behavior, source freshness and later traffic/Google outcomes.

Focused tests cover byte and identity mismatch, exact schema, artifact time boundary, locale/source scope, duplicate JSON keys, reverse comparisons, all delta classes and non-attribution. Verified against two existing, independently pinned real captures: unchanged canonical count and sitemap, no source changes, 10 render-only guide changes and 175 unchanged routes. Further explanation belongs in the private project ledger, not the public report. No new paid or GSC request, no revision of the existing festive review.
