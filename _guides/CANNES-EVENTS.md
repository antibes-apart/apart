# Mission J · Cannes event accommodation and train previews

| Steps | Result |
|---|---|
| 71–73 | A single bilingual template renders dated organizer evidence, official access links, and SNCF links for both legs. It reuses the site's booking inquiry, contact dock and navigation. It publishes no timetable, rate or demand volume. |
| 74–78 | Five draft pairs: MIPIM, Festival de Cannes, Cannes Lions, MIPCOM and Cannes Yachting Festival. The Cannes Yachting Festival guide distinguishes its two ports. MIPIM stays date-free because the organizer and the Palais show different first days. |
| 79 | Preview-only. All ten pages have noindex and are excluded from the generated production sitemap. There is no release switch for this family. Results: 35 local guide tests passed, including five new test methods. GitHub CI is configured to run 30 bilingual mobile/desktop journeys. |
| 80 | Keep this cohort separate from the H Christmas and I winter cohorts. There is no public exposure or Google measurement yet. After production verification, record its first live date and monitor at 7, 14 and 28 days independently. |

Current edition reviews: 15 December 2026; expires 29 December 2026. A stale build removes dates and the named venue, and directs the reader to official information. No public HTML, existing calculator, availability calendar or inquiry workflow was modified.

Run: `python3 -B _guides/build.py --as-of 2026-12-15 --preview --cannes-candidate --output /tmp/apart-cannes`.

Next: review any pre-existing Codex WIP for overlap without stacking it; run exact-head check, refresh organizer/rail evidence, verify each candidate has distinct lodging and transport intent, and add durable release gating only for the approved scope. No date-specific MIPIM claim until the sources agree or the differing scope is confirmed.
