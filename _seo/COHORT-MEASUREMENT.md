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
