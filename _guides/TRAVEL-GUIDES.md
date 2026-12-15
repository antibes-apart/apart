# Antibes travel guide release candidate · Missions M, N and O

The candidate branches from live J at `8b2d4bb275c237baab8370ad19db12c5fb4ee28c`. It prepares eighteen canonical routes. A release of this scope would take the 35-entry sitemap to 53. The merged K/L candidate would bring the starting count to 49 and the combined count to 67. The eighteen paths and exact delta are pinned and tested. The noindex review build is available from About, in English and French.

| Step | Decision | English | French |
|---:|---|---|---|
| 104 | Winter indoor anchor and harbour fallback | `/guides/antibes-in-january.html` | `/fr/guides/antibes-en-janvier.html` |
| 106 | Spring coastal outing with a turnaround | `/guides/antibes-in-april.html` | `/fr/guides/antibes-en-avril.html` |
| 107 | September beach supervision and shore alternatives | `/guides/antibes-in-september.html` | `/fr/guides/antibes-en-septembre.html` |
| 114 | Grasse station transfer, perfume museum and optional second visit | `/guides/day-trip-grasse-from-antibes.html` | `/fr/guides/excursion-grasse-depuis-antibes.html` |
| 115 | Biot village bus versus railway leg, glassmaking and ceramics | `/guides/day-trip-biot-from-antibes.html` | `/fr/guides/excursion-biot-depuis-antibes.html` |
| 116 | Cagnes transfer, village-only outing or Fondation Maeght | `/guides/day-trip-saint-paul-de-vence-from-antibes.html` | `/fr/guides/excursion-saint-paul-de-vence-depuis-antibes.html` |
| 124 | Picasso Museum ticket and visit timing | `/guides/picasso-museum-antibes.html` | `/fr/guides/picasso-museum-antibes.html` |
| 125 | Fort Carré monument versus surrounding park | `/guides/fort-carre-antibes.html` | `/fr/guides/fort-carre-antibes.html` |
| 126 | Cap coastal path sections, turnarounds and municipal closure review | `/guides/cap-antibes-coastal-path.html` | `/fr/guides/cap-antibes-coastal-path.html` |

## Evidence and withdrawal

The [source register](travel-guides.json) gives each variable claim an official source, a civil-date review window and bilingual fallback. On each Pages build the real Paris civil date selects the content. Expiry removes the corresponding claim and its date label. It keeps verified neighbouring claims, navigable guides and links to official information. The coastal-path notice uses the earlier of the review cutoff and the stated closure end. A Pages snapshot retains its build-time content until the next build. The fresh cards show their review cutoffs.

- **Months.** The climate values use Nice Airport station 06088001 as a regional reference. Each monthly mean uses the corresponding calendar month from 30 complete years across 1991–2020. Inputs have quality flags for both observations and full month coverage. The [derivation script](derive_seasonal_climate.py) accepts the original gzip. The preview recorded SHA-256 `e3adcc32e32a69b68cf7d4b5336d493b395518329103faa46da4753c226b91d7`. Seasonal examples use municipal evidence. September gives no particular lifeguard cutoff for a future season. [Licensed data](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-mensuelles/) · [Local beach information](https://www.antibes-juanlespins.com/annuaire-des-associations-1-1/plage-de-la-salis)
- **Day trips.** The Grasse guide uses the bus operator’s station-to-centre page and the museums’ current visitor page. The full-day option pairs two centre visits and leaves room for a shorter rainy-day plan. Biot keeps a verified direct Line 10 option and a check for the separate station-to-village leg. Saint-Paul pairs the Cagnes rail leg with ZOU 655 and keeps the Fondation as an optional distinct stop. Verify departures, stops and accessibility for the date of travel. [Sillages](https://sillages.paysdegrasse.fr/se-deplacer-entre-la-gare-sncf-et-le-centre%E2%80%91ville/) · [Musées de Grasse](https://musees.paysdegrasse.fr/infos-pratiques) · [Envibus](https://www.envibus.fr/le-reseau/ligne/ligne-10) · [ZOU !](https://zou.maregionsud.fr/fiches-horaires-des-bus-zou/alpes-maritimes)
- **Places.** Municipal sources support the museums’ usual Monday closure and the Cap path’s partial western closure. The dated municipal notice and order support the current coastal claim. The older Cap overview carries an earlier date. The exact closure claim is reviewed through 22 December 2026 and includes a link to newer orders. Access on a visitor’s date remains a separate check. [Picasso](https://www.antibes-juanlespins.com/sorties-loisirs/antibes-ville-de-culture/les-musees/le-musee-picasso/preparer-votre-visite) · [Fort Carré](https://www.antibes-juanlespins.com/sorties-loisirs/antibes-ville-de-culture/les-musees/le-fort-carre/preparer-votre-visite) · [Path notice](https://www.antibes-juanlespins.com/information/actualites/securisation-dune-partie-du-sentier-du-littoral-1)

The Grasse itinerary owns ordinary day-trip logistics. ExpoRose in K owns the event-specific visit. April owns the month decision and links to the Cap path owner for access. The existing TER, beach comparison and itinerary remain the broader planning entry points. February, November, the ferry and Èze trips, the Provençal market and rainy-day guide remain outside this scope pending distinct verified decisions.

## Verification and integration

Generate a noindex build with `python3 -B _guides/build.py --as-of 2026-12-16 --preview --travel-candidate --output /tmp/apart-travel-preview`. Serve the result over local HTTP and open `/about.html`. The exact branch workflow compares the candidate to its PR base, checks the corresponding archived source and runs the Pages Jekyll image under actual Paris time and fresh/stale fixture clocks. Browser journeys check the localized alternate, linked planning guide and existing enquiry entry point without submissions.

If #21 goes first, rebase this candidate onto the new main. A local integration trial against #21 at `915bfdac2c8ce705e3493508e2e61eb6acd1c43b` combined both generator registration paths without a conflict in `_guides/build.py`. About and the sitemap are generated files. If they conflict, start from the new base versions and regenerate them from the combined generator.

```sh
git restore --source=HEAD --staged --worktree about.html sitemap.xml
apart_rebase=$(mktemp -d)
python3 -B _guides/build.py --as-of 2026-12-16 --release --output "$apart_rebase/site"
cp "$apart_rebase/site/about.html" "$apart_rebase/site/sitemap.xml" .
git add about.html sitemap.xml
git rebase --continue
```

On the rebased branch, update `test_scoped_release_and_stable_fallback` in `_guides/test_annual_events.py`. Replace its fixed counts of 35 and 49 with the fresh sitemap count equalling the baseline count plus the fourteen annual routes. Its exact URL addition check stays in place. The trial verified 49 → 67 with byte-identical existing public files apart from About and the sitemap. Rerun the candidate workflow against the new main after any rebase. The deployment and separate measurement gates are tracked in Project Brain.
