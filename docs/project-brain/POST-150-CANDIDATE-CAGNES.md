# Post-150 candidate · Cagnes museum choice — 23 December 2026

This is a candidate execution tracker, not a public release or a traffic claim.

- Current separately verified production baseline: PR #105, exact main `45f91f1fcda1150a0c53baff0efa633ed13257f6`, 191 canonical sitemap URLs.
- [Draft #106](https://github.com/antibes-apart/apart/pull/106) remains independent, awaiting its scoped publication decision. No changes were made to it.
- [Draft #107](https://github.com/antibes-apart/apart/pull/107), exact head `c584ab4b20240c6630f669dbd0f0ab2e81b69d79`: one existing bilingual Cagnes guide compares Renoir's separate estate with the Haut-de-Cagnes château. No new URL or competing canonical. Extend, rather than duplicate, the existing visitor intent.
- [Municipal Renoir venue](https://musees.cagnes.fr/musee-renoir/) and [municipal operating calendar](https://musees.cagnes.fr/acces-horaires/) support four scoped claims: separate site and collections, independent approach and mobility-assistance caveat, combined same-day museum ticket conditional on actual terms and transport, shared recurring closure days. Review started December 23, 2026; expires January 12, 2027, inclusive. Official source links remain when stale. No dates of availability, admission price, timetable, physical access guarantee, rates or booking assumptions introduced.
- Exact generated public delta: `guides/day-trip-haut-de-cagnes-grimaldi-from-antibes.html` and `fr/guides/excursion-haut-de-cagnes-grimaldi-depuis-antibes.html` only. Sitemap byte-identical (191), existing About and all commercial, inquiry, calculator, rates, booking, availability files unchanged.
- Local tests: 161 guide, 68 SEO, 11 tourism, five tool and five Node tests passed (250 total). Exact 8/8 candidate blobs confirmed after upload. Local Chromium unavailable; [exact hosted CI 51451128619](https://github.com/antibes-apart/apart/actions/runs/51451128619) completed successfully. Exact logs confirm the same 245 Python + five Node tests, pinned Jekyll parity and 24/24 GET-only journeys, January 1/current and January 13/stale, EN/FR, 320/390/1280 px with and without scripts. No inquiry submission.
- Public deployment, indexation, impressions, clicks, enquiries, reservations: no new evidence; no spending, GSC or cadence changes.
- Remaining gate: scoped owner publication approval, exact Pages deployment and custom-domain verification. If #106 lands before #107, rebase and retest against the new baseline.
- Next eligible mission: improve an existing regional planning owner with a genuinely distinct verified traveler decision; do not generate a competing Cagnes, boat or coastal-walk canonical.

The source-data and implementation note are maintained in the exact candidate's `_guides/TRAVEL-GUIDES.md` and `_guides/travel-reserve.json`.
