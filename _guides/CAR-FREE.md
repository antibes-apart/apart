# Apart Antibes car-free guides

Three French/English guide pairs for separate travel decisions. The owner approved these six routes for release. The homepage and About link to them, and the release adds reciprocal hreflang, self-canonicals and six entries to the site sitemap. The separate review build still serves noindex pages.

| Traveller’s decision | English route | French route |
| --- | --- | --- |
| Getting around Antibes after arriving by train | `/guides/antibes-without-car.html` | `/fr/guides/antibes-sans-voiture.html` |
| Choosing a Côte d’Azur TER day trip from Antibes | `/guides/french-riviera-without-car-ter.html` | `/fr/guides/cote-azur-sans-voiture-ter.html` |
| Getting from Nice Airport to Antibes by train with luggage | `/guides/nice-airport-to-antibes-by-train.html` | `/fr/guides/aeroport-nice-antibes-en-train.html` |

## Source review and editorial decisions

Reviewed on 14 December 2026. The guide about Antibes starts at the train station and offers an old-town/Gravette outing or a separate Ponteil/Salis outing, with the latter options backed by the same eligible municipal beach records as the published comparator. It makes no claim about walking time, step-free access or accommodation location. [TER station information](https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/gares/antibes-87757674) · [Antibes Tourist Office mobility guide](https://www.antibesjuanlespins.com/decouvrir/les-incontournables/antibes-juan-les-pins-pour-un-tourisme-durable) · [Beach guide](https://www.antibesjuanlespins.com/decouvrir/les-incontournables/les-plages)

The regional page compares four actual planning decisions. Cannes is a waterfront outing around the Palais and Croisette. In Nice, the visitor chooses an old-town or seafront outing and plans the onward leg from Nice-Ville. For Monaco, the station exit depends on whether the visitor starts at the port or Le Rocher. For Menton, the old town and Sablettes form one outing, and the visitor checks the chosen station and return. [Palais des Festivals](https://www.palaisdesfestivals.com/informations-pratiques/acces-deplacement/) · [Nice Tourist Office](https://www.explorenicecotedazur.com/en/explore/towns-villages/coastal-area/nice/) · [SNCF Monaco station map and exits](https://www.garesetconnexions.sncf/fr/gares-services/monaco-monte-carlo/infos-pratiques) · [Menton Tourist Office](https://www.menton-riviera-merveilles.fr/offres/plage-des-sablettes-menton-fr-3051695/)

SNCF Connect displayed a dated sample for 15 December 2026 with direct TER examples for all four corridors. The preview links to those planners and tells visitors to check the date, train stops, changes and return. It does not reproduce schedule rows, durations, frequencies or prices. [Cannes](https://www.sncf-connect.com/train/horaires/antibes/cannes) · [Nice](https://www.sncf-connect.com/train/horaires/antibes/nice) · [Monaco](https://www.sncf-connect.com/train/horaires/antibes/monaco) · [Menton](https://www.sncf-connect.com/train/horaires/antibes/menton)

The airport page separates terminal travel, the rail entrance and boarding. The airport identifies Grand-Arénas as the tram connection and publishes a Terminal 1 pedestrian option. The onward train should be checked for both Nice Saint-Augustin and Antibes stops. The guide does not promise a fixed fare, connection time, last departure, or accessibility. [Nice Airport rail directions](https://www.nice.aeroport.fr/acces/trains) · [SNCF Connect stop details](https://www.sncf-connect.com/train/horaires/nice/antibes)

A later detail-page candidate would be **choosing a Monaco–Monte-Carlo station exit for Port Hercule versus Le Rocher**. It answers a different on-arrival question. It would need independently reviewed route and level-change details. There are no per-city clones in this preview.

## Generator and verification

[The route catalogue](car-free.json) stores distinct family intent, endpoints, route modes, planning copy in both languages, source URLs and review dates. The renderer reuses the existing guide shell, related links, release machinery and enquiry CTA. It checks mode-specific official sources, connected airport steps, distinct day-trip destinations, complete bilingual copy, and the eligible Antibes place IDs. Evidence expires after 120 days. An expired or missing source or required place drops that entire language pair from new builds. The schema excludes schedule fields. Explicit content and indexing approvals and the release flag are all required for indexable output.

From the repository root with Python 3.10+, Playwright and Chromium:

```sh
apart_routes=$(mktemp -d)
python3 -B -m unittest discover -s _tourism -v
python3 -B -m unittest discover -s _guides -p 'test_*.py' -v
python3 -B _guides/build.py --as-of 2026-12-14 --preview --output "$apart_routes/preview"
python3 -B _guides/browser_routes.py "$apart_routes/preview" --screenshots "$apart_routes/screens"
python3 -B _guides/build.py --as-of 2026-12-14 --release --output "$apart_routes/release"
python3 -B _guides/browser_routes.py "$apart_routes/release" --release
```

The browser suites enter through About and the homepage at 320, 390 and 1280 px, switch languages and activate the localized enquiry link by keyboard. They also check the direct email and WhatsApp fallback links without JavaScript. Browser checks allow only same-origin GETs. CI verifies that the static archive adds just the six guide routes and changes only generated discovery and sitemap blocks, preserving both beach pages byte-for-byte. It also verifies that the release generator reproduces the committed Pages output. Updating the checked-in HTML triggers the repository’s normal GitHub Pages build on main.
