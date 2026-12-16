# Mission I · winter festivals and floral escapes

Reconciled from PR #16 onto current main following the M/N/O release. Ten exact bilingual routes are pinned in `winter-release.json`. The noindex preview stays disposable. The public candidate is 67 → 77 sitemap URLs and preserves every existing public file except About and sitemap updates. The Paris civil date selects verified copy through December 29 inclusive, or date-free fallback on the same canonical URLs afterwards. The static snapshot requires a subsequent Pages build when the review expires. Ship only after the actual GitHub Pages and bilingual browser checks pass.

## Five preview pairs

The Nice guide owns the winter comparison and its type filters. The filters are crawlable fragment links to the event categories. They generate no filter URLs or separate comparison page. The comparison calculates inclusive overlaps of official programme dates. Actual sessions and transport may differ. About links to all five guides. Each guide links to the comparison, the unchanged itinerary planner and the localized enquiry flow.

| Step | Decision and preview status | English path | French path |
|---:|---|---|---|
| 64 | Nice day versus evening carnival session, reservation and city access. Published dates are confirmed. | `/guides/nice-carnival.html` | `/fr/guides/carnaval-nice-depuis-antibes.html` |
| 65 | Menton exhibition versus a ticketed parade. Published dates are confirmed. | `/guides/menton-lemon-festival.html` | `/fr/guides/fete-citron-menton-depuis-antibes.html` |
| 66 | Mandelieu town programme versus seafront Corso or separate countryside outing. Published dates are confirmed. | `/guides/mandelieu-mimosa-festival.html` | `/fr/guides/fete-mimosa-mandelieu.html` |
| 67 | Tourrettes village weekend, bus versus car. The dates and village are confirmed. Parade and parking details are pending. | `/guides/violet-festival-tourrettes.html` | `/fr/guides/fete-violettes-tourrettes-sur-loup.html` |
| 68 | Monaco harbour ceremonies versus remote WRC stages. The dates and announced ceremonies are confirmed. 2027 spectator zone maps and road restrictions are pending. | `/guides/monte-carlo-rally.html` | `/fr/guides/rallye-monte-carlo-depuis-antibes.html` |

No reserve replacement was needed. The tourist and rail intent is distinct from Christmas markets. No search volume, Trends values or current Search Console impressions were collected. Public queries in French and English surfaced the official editions and practical pages below. They establish intent and provenance. They provide no controlled geographic or volume measurement.

| Step | EN query hypothesis | FR query hypothesis | Monthly volume |
|---:|---|---|---|
| 64 | Nice Carnival accommodation in Antibes | logement carnaval Nice Antibes | null |
| 65 | Menton Lemon Festival from Antibes | fête du citron Menton depuis Antibes | null |
| 66 | Mandelieu Mimosa Festival | fête du mimosa Mandelieu hébergement | null |
| 67 | Tourrettes-sur-Loup Violet Festival | fête des violettes Tourrettes-sur-Loup | null |
| 68 | Monte Carlo Rally spectator trip | rallye Monte-Carlo hébergement Antibes | null |

## Evidence and limits

The [structured source register](winter.json) was checked on 15 December 2026. Source review expires on 29 December inclusive. Activity dates stay separate from edition dates. Ticket status applies only to the named option, links to the official source and expires independently. The preview has no inventory integration, fares, transport schedules, physical-route verification or booking functionality.

- **Nice, 9–28 Feb.** The organizer confirms the edition, selected Place Masséna sessions and free standing areas by reservation. The opening announcement says early January for ticketing, with no stock claims or exact opening date. Tram approach and rail return have separate official links. [Official edition](https://www.nicecarnaval.com/edition-2027/) · [Programme](https://www.nicecarnaval.com/edition-2027/programme-officiel/) · [Standing reservation rules](https://www.nicecarnaval.com/actualite/carnaval-de-nice-2027-decouvrez-le-programme-et-les-grandes-nouveautes-de-ledition-vive-lamour/) · [Tram network](https://www.lignesdazur.com/plans-du-reseau/)
- **Menton, 13–28 Feb.** The 2027 organizer listing requires admission for the Biovès exhibition. Historical schedule blocks coexist on that page and were excluded. The organiser announces Sunday parades on 14, 21 and 28 February. The guide distinguishes grandstand tickets from other options and leaves availability to the official ticketing page. [Exhibition](https://www.fete-du-citron.com/Exposition-de-motifs-d-agrumes.html) · [Parades and grandstand notice](https://www.fete-du-citron.com/corsos-des-fruits-dor.html) · [Menton station](https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/gares/OCE87756486)
- **Mandelieu, 10–14 Feb.** The tourist office confirms the town programme and 14 Feb coastal Corso. The ticket record describes the grandstand option. Tanneron excursions are separately listed. Compare the town’s Palm Bus connection with the La Napoule rail option and confirm actual stop and return service. No shuttle is assumed. [Tourist office programme](https://www.mandelieu-tourisme.com/evenementiel/mimosa/fete-mimosa/) · [Official ticket information](https://boutique.mandelieu-tourisme.com/fete-mimosa.html) · [Town bus network](https://www.mandelieu.fr/17209-le-reseau-de-transport-de-cannes-pays-de-lerins-palm-bus.htm)
- **Tourrettes, 6–7 Mar.** The municipality announced the dates and the regional tourist office confirms them and the village centre. Its detailed programme is still pending. Vence confirms the regional westbound bus connection. Verify weekend times and festival arrangements. [Regional listing](https://cotedazurfrance.fr/offres/fete-des-violettes-tourrettes-sur-loup-fr-2945918/) · [Municipal announcement](https://www.tourrettessurloup.com/?action=view&data=WzIwNDcsIjZlNjU3NjM1MjY4ZSIsMCwwLDE4MDUsMV0&endpoint=view_in_browser&mailpoet_router=) · [Vence network](https://vence.fr/transports-au-depart-de-vence/)
- **Rally, 21–24 Jan.** The organizer gives the dates and Quai Albert 1er ceremonies. The 20 Jan Gap shakedown and the separate Historic rally are outside the edition window. Do not reuse 2026 spectator maps, and verify the current restrictions for any mountain stage. [ACM edition](https://acm.mc/epreuves/rallye-automobile-monte-carlo/) · [Official course](https://acm.mc/epreuves/rallye-automobile-monte-carlo/evenement/parcours/) · [Monaco station](https://www.garesetconnexions.sncf/fr/gares-services/monaco-monte-carlo/infos-pratiques)

## Release checks
Run the exact diff gate, the regression suite, and the pinned Pages/Jekyll comparison for fresh and expired builds. Run the keyboard, mobile, reciprocal-language and enquiry journeys on the noindex preview and rendered Pages without submitting the form. Verify the public domain and sitemap after deployment; do not claim indexing.
