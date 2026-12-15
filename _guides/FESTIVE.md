# Mission H · Christmas markets and festive trips

Reconciled against Apart main `597adf852d29a86c44c6b116f7503b8aa8ffc7e6`, with 15 sitemap URLs. This branch adds five FR/EN preview pairs. The default preview and release commands retain their former behaviour. All seasonal output stays in disposable build directories. A release simulation can test indexable files and sitemap changes, while the manifest reports publication approval as false. There are no committed public seasonal pages or deploy changes.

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
- **Nice.** The village listing confirms 26 Nov–3 Jan; 25 Nov was the original inauguration before postponement. The operator’s map locates Gare Thiers and Masséna on line 1. The separate rink dates are from the city’s own rink section. Service, festive hours and approach suitability need checking on the day. [Village detail](https://www.explorenicecotedazur.com/evenement/le-village-de-noel-a-nice/) · [City programme](https://www.nice.fr/noel-a-nice/) · [Tram map](https://www.lignesdazur.com/uploads/plan_autour_du_tram_1_09_2025_web_ca8437fca7.pdf)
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

These are seasonal owners. They link back to the unchanged general rail plans and itinerary tool. Cancelled, expired, unannounced and stale editions withdraw current dated claims. Preview retains a plain official-source fallback; release simulation excludes ineligible pairs. A simulation with fewer than two qualified city details omits the whole cluster to preserve the comparison and navigation. No future edition has been asserted.

## Build and evidence

```sh
festive_review=$(mktemp -d)
python3 -B _guides/build.py --as-of 2026-12-15 --preview --festive-candidate --output "$festive_review/preview"
python3 -B _guides/build.py --as-of 2026-12-15 --release --festive-candidate --output "$festive_review/candidate"
python3 -B _guides/browser_festive.py "$festive_review/preview" "$festive_review/candidate"
```

Use the preview for review. About links to the hub, and the hub links to each local decision page. Existing shared enquiry navigation is tested without submission. The simulation adds 10 self-canonical URLs, with reciprocal FR/EN alternates and 25 total sitemap URLs. The deployed count is still 15. Exact production release and initial exposure cohort are pending owner decision. If an approved release happens, record its exact head, Pages deployment, separate public-domain checks and the existing 7/14/28-day gate dates. Next implementation is Mission I using the same edition model, with fresh official source checks.
