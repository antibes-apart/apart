# Mission H · Christmas markets and festive trips

This release adds the five approved FR/EN pairs to the previous 15-URL sitemap. [The release allowlist](festive-release.json) pins the exact routes. About provides discovery; each guide links to its translation, the itinerary planner and the existing enquiry flow. The separate review build still serves noindex pages.

| Step | Intent and page decision | English | French |
|---:|---|---|---|
| 54 | Comparison by date, rail return and a two-day plan | `/guides/riviera-christmas-markets.html` | `/fr/guides/marches-noel-cote-azur-en-train.html` |
| 55 | Local venue choices, family activities and the separate Juan-les-Pins stop | `/guides/antibes-christmas-market.html` | `/fr/guides/marche-noel-antibes.html` |
| 56 | Nice-Ville, tram map, Albert 1er village versus separate ice rink | `/guides/nice-christmas-market.html` | `/fr/guides/marche-noel-nice-depuis-antibes.html` |
| 57 | Central Cannes village versus Pantiero or La Bocca, family and evening choices | `/guides/cannes-christmas-market.html` | `/fr/guides/marche-noel-cannes-depuis-antibes.html` |
| 58 | Port Hercule outing, station orientation and a dated family programme | `/guides/monaco-christmas-village.html` | `/fr/guides/village-noel-monaco-depuis-antibes.html` |

## Claim boundaries and conflicts

Reviewed 15 December 2026. [Structured evidence register](festive.json). An edition has a recurring stable ID, explicit year and status. Each venue component has a source, scoped date range, ticketing policy and expiry. Time windows use local civil dates, including the end date. Current verification expires at the end of 22 December. Refresh primary sources before any publication, or before retaining dated claims in later builds.

- **Antibes.** The city lists the port village and old-town activities for 5 Dec–3 Jan, and a separate Juan-les-Pins programme starting 19 Dec. The tourist office supplies the explicit calendar years. Earlier commercial listings use different starts. No private apartment route, walk time or activity price is included. [City programme](https://www.antibes-juanlespins.com/information/agenda/evenements-ponctuels/passez-les-fetes-de-fin-dannee-a-antibes) · [Tourist office edition](https://www.antibesjuanlespins.com/a-voir-a-faire/sortir/agenda-tous-les-evenements/fetes-de-fin-d-annee-2032046)
- **Nice.** The village listing confirms 26 Nov–3 Jan; 25 Nov was the original inauguration before postponement. The operator’s map locates Gare Thiers and Masséna on line 1. The separate rink dates are from the city’s own rink section. Service, festive hours and approach suitability need checking on the day. [Village detail](https://www.explorenicecotedazur.com/evenement/le-village-de-noel-a-nice/) · [City programme](https://www.nice.fr/noel-a-nice/) · [Tram map](https://autourdemoi.lignesdazur.com/fr/schedules/line/L1)
- **Cannes.** 27 Nov was the inauguration. Both official pages give 28 Nov–3 Jan for the central village. The city puts the Pantiero funfair and La Bocca activities in separate programme sections. The Palais identifies Allées de la Liberté facing it; a specific station-to-venue pedestrian route was not physically verified. [Municipal detail](https://cannes.com/fr/dossiers-cannes-com/annee-2026/noel-a-cannes-2026.html) · [Cannes Tourism](https://en.cannes-france.com/offers/christmas-village-cannes-en-5232825/) · [Palais access](https://www.palaisdesfestivals.com/informations-pratiques/acces-deplacement/)
- **Monaco.** The municipality confirms 4 Dec–3 Jan at Port Hercule, with the listed family programme beginning 19 Dec. SNCF identifies Pont Sainte Dévote for the station. Particular exits, grades and uninterrupted step-free access were not verified. [Municipal detail](https://www.mairie.mc/le-village-de-noel) · [Station information](https://www.garesetconnexions.sncf/fr/gares-services/monaco-monte-carlo/infos-pratiques)
- **Hub-only.** Menton’s dated window is the town programme. Grasse’s 11–13 Dec market had ended at review. Only show official next-edition context. Cagnes’s 12–24 Dec centre-town market is a narrower window than the city’s overall programme. These three do not create detail routes. [Menton agenda](https://www.noel-menton.fr/agenda.php) · [Grasse market](https://www.ville-grasse.fr/agenda/noel-a-grasse/) · [Cagnes market](https://ville.cagnes.fr/actualites-csm/marche-de-noel-du-centre-ville-12-24-decembre-2026/)

## Query hypotheses and intent review

Dated public searches on 15 December returned official and commercial results in both languages. Examples are the [FR Antibes-base comparison](https://www.csideantibes.com/post/noel-cote-d-azur-2026-marches-antibes), [EN comparison](https://www.csideantibes.com/en/post/christmas-on-the-french-riviera-2026-markets-antibes) and [EN Cannes event listing](https://en.cannes-france.com/offers/christmas-village-cannes-en-5232825/). These results support intent and reveal date conflicts. They supply no reliable query volume. Search geography was not controlled, so EN UK/US and FR France remain targeting hypotheses. No Trends values, current GSC impressions, search volume or traffic forecast were collected. The existing GSC checkpoint is unchanged.

| Owner | EN seed | FR seed | Monthly volume | Reason for separate intent |
|---|---|---|---|---|
| 54 | French Riviera Christmas markets by train | marchés de Noël Côte d’Azur en train | null | Compare cities and dates to pick a rail trip |
| 55 | Antibes Christmas market | marché de Noël Antibes | null | Choose among short local outings with distinct venues |
| 56 | Nice Christmas market from Antibes | marché de Noël Nice depuis Antibes | null | Decide station approach and village versus rink |
| 57 | Cannes Christmas market from Antibes | marché de Noël Cannes depuis Antibes | null | Pick central market, funfair or district event |
| 58 | Monaco Christmas village from Antibes | village de Noël Monaco depuis Antibes | null | Plan the harbour outing and return approach |

These guides keep their canonical URLs across editions. Cancelled, expired, unannounced and stale editions withdraw dated claims and show official links and evergreen planning information. The hub distinguishes the review status for each destination. No future edition has been asserted.

## Build and evidence

```sh
festive_review=$(mktemp -d)
python3 -B _guides/build.py --as-of 2026-12-15 --preview --festive-candidate --output "$festive_review/preview"
python3 -B _guides/build.py --release --output "$festive_review/release"
python3 -B _guides/build.py --as-of 2026-12-23 --release --render-pages --output "$festive_review/stale"
```

The ordinary release generates Jekyll sources. The existing GitHub Pages build selects the content for the civil date in Europe/Paris and serves static HTML. Fresh dated claims display their review cutoff. A served page is a snapshot of the last Pages build. On a later build the dated claims disappear if review has expired, even when the event is still running. Verify official sources again before extending a review. The pinned dates above apply to local QA only.

The release check compares the exact two changed existing public files and ten new files, verifies all 25 sitemap URLs, and compares Jekyll output against the generator with the actual civil date and a stale fixture. Browser checks begin at About in both languages, test mobile, desktop and no-JavaScript navigation, and open the existing enquiry path without submitting.

Mission I is in its own draft, stacked on the last H preview. After the H squash, Mission I can replay only its own commits with `git rebase --onto origin/main d6fc574c405d1ba0a78b50f4bc9b2a399bdc95e5 feature/apart-winter-guides`, then retarget to main and re-run its scope and URL baseline checks against the released H routes.


## 23 December scoped source renewal

Municipal programmes independently rechecked for Antibes and Monaco; each runs through 3 January 2027, including the separate Juan-les-Pins rink. The initial Dec15–22 evidence interval is retained. The separate Dec23–Jan3 renewal applies only to Antibes and Monaco programme/map/station records. Nice, Cannes and other places retain their original expiry; no review extended without verification. The existing regional hub necessarily reflects only these two renewed rows. Two independent visitor notices: municipal museums/Fort Carré close at 16:00 on Dec24 and Dec31, ticket offices 15:30 (review expires Dec31); SNCF line 04 announces interrupted rail circulation between Nice and Ventimiglia in both directions 22:00–06:00 Sunday–Thursday nights, works scheduled to Dec10 2027, but this festive advisory is scoped through Jan3. It does not imply a particular train, substitution or holiday exception. After each window, dated notices withdraw; no inferred opening, cancellation or transport promise. No new URLs, sitemap, property, contact, rates or tools changes.
