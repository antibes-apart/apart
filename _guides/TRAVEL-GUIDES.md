# Antibes travel guide release candidate · Missions M, N and O

This candidate is rebased onto K/L merge `587cf30fc744ea063b8ec6655f79bcd467390657`. The exact eighteen pinned canonical routes take the committed sitemap from 49 to 67. About provides English and French discovery in the noindex review build.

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

The 16 December Paris-time review reconfirmed the underlying sources. The Cap path’s western closure order runs through 31 May 2027 and carries a 22 December review cutoff. The municipal register separately lists December works under 3433/26 through 18 December and Fort Carré-area circulation works under 3417/26. The December claim expires at the end of 18 December. The Fort works note expires at the end of its 22 December review window. Visitors should verify their approach against the municipal access map, current orders and posted signs. The monument and park remain separate checks. Exact works boundaries were not verified. [Municipal register](https://deliberations.antibes-juanlespins.com/jsp/summary_orders.jsp?role=usager) · [Fort Carré access and visitor information](https://www.antibes-juanlespins.com/sorties-loisirs/antibes-ville-de-culture/les-musees/le-fort-carre/preparer-votre-visite)

The completed rebase regenerated About and the sitemap, retained K/L output and updated the annual test to verify the exact fourteen-route difference independently of the total. Winter and the ten private reserve routes remain distinct future candidates.


## December 16 reserve follow-through

Five remaining distinct intents, ten candidate URLs: February package as a month-level practical plan plus Open Licence station values 9.8 °C / 53.6 mm from the same 30 qualified years; Lérins independent outbound/return ferry decision; Èze-sur-Mer station versus hilltop village; Provençal grocery market; and rainy-day time-budget choices separate from the Picasso guide. The December 21 exception is retired after the date. Existing 18 guide sources, itinerary, inquiries, booking controls and existing production pages unchanged except About links and sitemap. Release verification expects 77 → 87.


## Mission P: accommodation decisions

Steps 131–136: three bilingual comparison pairs for Nice, Cannes and Juan-les-Pins. Normalized arrival/shore/daily-use axes each backed by sources for both sides, distinct circumstance to choose the other place and explicit disclosure of central Antibes apartment-owner perspective. Each owns a where-to-stay decision, not a local route, beach directory or single event. No rates, rank, absolute commute claims or claimed search volumes. Menton and Monaco remain pending independent enough decisions and verification; no duplicate mutation of existing routes. Step 139 staged scope only: 87 → 93; Step 140 starts on verified live release, not from preview.


### Mission P Eastern follow-through

Steps 137–138: comparison pairs for Menton and Monaco. Menton fits when gardens/old town and repeat visits toward the Italian border drive the stay; compare its central/Garavan rail stops. Monaco wins for repeat neighbourhood visits or evenings rather than a single rail outing; use current official station exits and public lift map, and refer readers to official entry checks without interpreting current rules. Sources independently expire. Neither claims accommodation tariffs, train times, legal eligibility or search volume. Step 139 exact proposed sitemap 93 → 97, only About/sitemap existing HTML touched. Step 140 requires actual launch and search evidence.

**November station split (M108).** The same Open Licence gzip above reproduces both readings without filling gaps: November temperature at Nice Airport 06088001: 13.3 °C (30/30 full quality-flagged years, 1991–2020); November rainfall at Antibes–Garoupe 06004002: 140.3 mm (30/30, same period). Nice Airport rainfall did not pass the completeness gate for November 2005 and is withheld. Garoupe temperature is incomplete and is withheld. The municipal archaeology, Posidonia and Exflora rules are independent claim records, not blanket town rules. The two museum holiday entries intentionally do not infer whether archaeology opens November 11.

## Lérins crossing decisions · 22 December 2026

The existing Lérins pair owns island choice and the train-to-boat connection. The original guide lacked a direct Sainte-Marguerite ticket link, the distinction between return rules and a practical fallback for a missed crossing. Keep the Cannes heritage walk and the TER comparison as separate entry points. Each links back to the same localized island guide. No new canonical, transport service, calendar, fare or apartment offer.

* [Cannes maritime directory](https://www.cannes.com/fr/cadre-de-vie/transports/se-deplacer-dans-cannes/liaisons-maritimes.html) distinguishes the operators. [Cannes tourism](https://www.cannes-france.com/decouvrir-visiter/iles-de-lerins/guide-de-visite/) describes the island walks and picnic options. Use [Trans Côte d’Azur](https://www.trans-cote-azur.com/achat-en-ligne/) for its same-day return and [Planaria](https://www.cannes-ilesdelerins.com/fr/billetterie/) for mandatory return selection. Confirm the exact boarding location directly since [ticket collection and boarding](https://www.trans-cote-azur.com/contact-et-acces/) can differ.
* Rechecked SNCF Connect [outbound](https://www.sncf-connect.com/train/horaires/antibes/cannes) and [inbound](https://www.sncf-connect.com/train/horaires/cannes/antibes). Keep the original outbound evidence start. The return check is scoped to this trip so it cannot refresh another guide. Walking and transfer buffers are planning advice.
* [Riviera Lines](https://www.riviera-lines.com/croisieres/navette-golfe-juan-ile-sainte-marguerite/) lists a winter closure for Golfe-Juan and optional sailings in season. Hold it as a departure recommendation pending confirmation of both legs for the visitor’s date. No separate route page. Operator-specific conditions expire independently after 12 January 2027 in the Paris build clock. Rebuild to apply withdrawal.
* Compare archived base and head with `verify_lerins_export.py`. Test the actual Pages build with `browser_lerins.py`. After acceptance, verify both localized island pages and their four entry links at the deployed commit. Monitor these six existing URLs as a cohort, keeping island decisions separate from the rail and port entry pages.
