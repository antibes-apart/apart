# Mission J · Cannes event accommodation and train previews

| Steps | Result |
|---|---|
| 71–73 | A single bilingual template renders dated organizer evidence, official access links, and SNCF links for both legs. It reuses the site's booking inquiry, contact dock and navigation. It publishes no timetable, rate or demand volume. |
| 74–78 | Five draft pairs: MIPIM, Festival de Cannes, Cannes Lions, MIPCOM and Cannes Yachting Festival. The Cannes Yachting Festival guide distinguishes its two ports. MIPIM stays date-free because the organizer and the Palais show different first days. |
| 79 | Scoped release candidate; exact ten routes pinned in cannes-release.json. Sources generate public FR/EN canonical and alternate links, existing enquiry entry points and sitemap 25 → 35. Jekyll Paris site.time removes unrefreshed dates and venue/access claims after 29 December 2026 while keeping each URL and official links. MIPIM remains date-free. |
| 80 | Keep this cohort separate from the H Christmas and I winter cohorts. There is no public exposure or Google measurement yet. After production verification, record its first live date and monitor at 7, 14 and 28 days independently. |

Current edition reviews: 15 December 2026; expires 29 December 2026. A stale build removes dates and the named venue, and directs the reader to official information. Only the ten new release sources, About discovery links and sitemap were generated. No existing holiday pages, calculator, availability calendar or inquiry workflow was modified.

Run: `python3 -B _guides/build.py --as-of 2026-12-15 --preview --cannes-candidate --output /tmp/apart-cannes`.

Next: review any pre-existing Codex WIP for overlap without stacking it; run exact-head check, refresh organizer/rail evidence, verify each candidate has distinct lodging and transport intent, and add durable release gating only for the approved scope. No date-specific MIPIM claim until the sources agree or the differing scope is confirmed.
