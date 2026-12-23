# Offline festive and winter source review queue

This lane complements (not replaces) the travel-source review queue. It covers the approved festive hub/details and approved winter comparison/details, including hub-only first programme cards, programme windows, ticket/source references, access and return links, and individually bounded advisories. It intentionally excludes annual/Cannes events, unrelated tourism source registers, property/pricing/inquiry, live origin and Search Console.

Run locally on an exact checked-out revision:

```sh
python3 -B _guides/calendar_review_queue.py --as-of 2026-12-23 --lead-days 7 --output /tmp/calendar-review-private.json
```

The CLI reports the exact clean checked-out source revision when Git and the scoped source/renderer files are clean; otherwise null. Registry fingerprints use SHA-256 of canonical JSON, not raw source bytes. The report is private/non-public and is never deployed or automatically renewed. It checks the complete local release renderer and sitemap, exact canonical/hreflang pair, and every included primary event's actual date marker in both locale outputs. A city's hub card is checked independently of another city with coincident dates. It enumerates distinct source occurrences, deduplicates source IDs within each registry, includes actual source-review windows separately from release-effective windows, and emits explicit review due times and impacted paths. The upcoming expiry is a review deadline, not the date when the event ends. Ended historical scopes and withdrawn advisories are not automatic renewal tasks. Sources with expired evidence are not inferred to represent cancelled programmes, closed venues, or running transport. Do not equate any source or raw renderer check with live origin, Google indexation, visitor behaviour or attribution.

The winter release's original Dec16–29 scope remains separate from the independently renewed Mimosa scope (Dec22–Jan5). The utility understands the festive independent renewal field and keeps previous periods truthful; it never creates that renewal. In particular, a festive source renewal does not renew unreviewed nearby cities or the shared train source. If an unknown source invalidates the renderer, stop rather than invent a current state.

Baseline report on #101, 2026-12-23: 50 source references, 35 distinct source records, 12 primary event owners, 187 exact local canonical URLs. Twelve records need review, one ended scope, eighteen winter records due within seven days, four not due; next current expiry Dec29. The separate current private ledger and later exact deployed evidence supersede the counts as appropriate. Do not duplicate existing scheduled source checks.
