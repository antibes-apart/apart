# Beach station comparison preview

## Cohort selection

Editorial score out of 2 per criterion. Evidence and distinct intent matter most. No new Search Console demand was assumed.

| Candidate | Evidence | Distinct intent | Refreshability | FR/EN value | Enquiry relevance | Total / 10 |
|---|---:|---:|---:|---:|---:|---:|
| Choose Antibes or Juan-les-Pins for a named beach | 2 | 1 | 2 | 2 | 2 | 9 |
| Choose a Monaco station exit for Port Hercule or Le Rocher | 1 | 2 | 1 | 2 | 1 | 7 |
| Choose a Nice Airport terminal connection with luggage | 2 | 0 | 2 | 2 | 1 | 7 |

The beach decision gets a section on the existing Antibes without a car guide. The existing guide already covers arriving by train and choosing a beach, so a second route would compete for the same intent. The comparator remains the destination for exhaustive facilities. The airport option overlaps the published airport guide. The Monaco option needs a local review of exit and level-change details.

| Language | Preview destination on an existing route |
|---|---|
| EN | `/guides/antibes-without-car.html#beach-stations` |
| FR | `/fr/guides/antibes-sans-voiture.html#beach-stations` |

Home and About already link to the localized guide. Its preview section links to the corresponding comparator and unchanged itinerary planner. The comparator links back to the section, and the guide retains the shared localized enquiry path. There are no new page URLs or sitemap entries. The preview guide and comparator keep the existing noindex policy.

## Evidence and limits

Checked on 15 December 2026. Treat the station choice as planning guidance based on the official station and destination references, with map and operator links for checking the exact journey. The preview gives no time, distance, frequency, tariff or step-free guarantee. There is no on-the-ground route survey.

- Antibes for the old-town harbour and the seafront towards the Cap. The city identifies Port Vauban or Quai Henri Rambaud for the Gravette and the Ponteil separately. [Antibes station](https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/gares/antibes-87757674) · [Gravette city listing](https://www.antibes-juanlespins.com/annuaire-des-associations-1-1/plage-de-la-gravette) · [Ponteil city listing](https://www.antibes-juanlespins.com/annuaires-des-equipements/plage-du-ponteil)
- Juan-les-Pins for the local waterfront. The station is on Avenue de l’Esterel. The city's Dulys page names sections I and II and gives an area address, without proving individual entrances or a station-to-sand walking route. [Juan-les-Pins station](https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/gares/juan-les-pins-87757666) · [Dulys city listing](https://www.antibes-juanlespins.com/annuaire-des-associations-1-1/plage-dulys)
- Visitors verify their train stops with the operator and their approach with the tourist maps. [SNCF Connect](https://www.sncf-connect.com/train/horaires/antibes/juan-les-pins) · [FR beaches](https://www.antibesjuanlespins.com/decouvrir/les-incontournables/les-plages) · [EN beaches](https://www.antibesjuanlespins.com/en/discover/the-must-sees/the-beaches) · [FR map](https://www.antibesjuanlespins.com/plan-de-ville-antibes-juan-les-pins) · [EN map](https://www.antibesjuanlespins.com/en/city-map)
- Toilets and shower counts come from the existing eligible public facilities rows. Dulys II toilets are unreported. Named sections stay separate, and the source sector is not used to infer a nearest station. The municipal facilities source has revision 29 July 2026 and Open Licence 2.0 attribution. [Official data catalogue](https://www.data.gouv.fr/datasets/plages-dantibes-juan-les-pins/)

## Preview, rebuild and next decision

The template joins explicitly mapped facility IDs to the same validated comparison groups and provenance used by the live comparator. Station references expire after 120 days for this section. If a station lacks eligible mapped entries or the review date is out of range, the section falls back to official planning links. If the main route fails its own pre-existing gate, the whole family remains absent in that build.

CI builds and replays the preview, exercises a no-JS stale fixture, checks keyboard journeys from Home and About at 320, 390 and 1280 px, and checks both localized enquiry paths without submission. The published export and regenerated release must exactly match main `09f313438f1eb77f898b1c147c9d03ae574bf539`. The planner and calculator files are unchanged.

Build locally with `python3 -B _guides/build.py --as-of 2026-12-15 --preview --output /tmp/apart-station-review` using an unused destination. Next, review the copy and links and refresh the official evidence if needed before requesting a separately approved in-place release. Separate Search Console and release steps are pending.
