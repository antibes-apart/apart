# Mission C · Antibes tourism data

The pipeline builds a dated Antibes reference for future trip-planning work. It uses Python 3.10+ on Linux and the standard library. Running a build reads local inputs and writes JSON to stdout.

## Reproduce the pilot

From the repository root:

```sh
work=$(mktemp -d /tmp/apart-mission-c.XXXXXX)
python3 -B -m unittest discover -s _tourism -v
python3 -B _tourism/pipeline.py build --as-of 2026-12-14 > "$work/pilot.json"
python3 -B _tourism/pipeline.py build --as-of 2026-12-14 > "$work/replay.json"
cmp "$work/pilot.json" "$work/replay.json"
sha256sum "$work/pilot.json"
python3 -B _tourism/pipeline.py build --as-of 2026-12-14 --view eligible > "$work/eligible.json"
python3 -B _tourism/pipeline.py build --as-of 2026-12-14 --fixture before > "$work/before.json"
python3 -B _tourism/pipeline.py build --as-of 2026-12-14 --fixture after > "$work/after.json"
python3 -B _tourism/pipeline.py diff "$work/before.json" "$work/after.json"
```

The reference contains nine entities: one commune, one museum, two public libraries, two rail stations, a bus interchange, a footbridge transfer and an editorial itinerary component. The eligible projection keeps the four entities backed by reviewed open-licence fields. Eligibility is a data check. The repository's publication still requires separate approval.

Both pilot runs give SHA-256 `393c5f33825dcfe52ef64da289839dcf6bc5e8b49b7520de3702031000cd7b59`. The replay scenario adds synthetic records to the pilot. One upstream name field changes between fixtures. The diff reports only `place:fixture:library` and the derived `component:fixture:library-visit`, with zero additions or removals. There is one exact duplicate fact and three expired facts in each fixture run.

## Source register and coverage

Machine-readable publisher, rights, allowed fields, evidence hosts and cadence are in [sources.json](sources.json). The pilot has public facts transcribed into reviewed snapshots, with source links on each emitted field.

| Source | Pilot coverage | Rights, refresh and acquisition |
| --- | --- | --- |
| Insee 2026 COG | Antibes name, commune identifier, département and region codes | Etalab Open Licence 2.0, annual edition. Attribution and publisher update date travel with each field. The exact published 2026 CSV has a local import and optional cached fetch. [Commune record](https://www.insee.fr/fr/metadonnees/geographie/commune/06004-antibes), [COG files](https://www.insee.fr/fr/information/8740222), [Insee terms](https://www.insee.fr/fr/information/2008466?page=copyright.htm) |
| Muséofile | Musée Picasso name, address, type and locality | Etalab Open Licence 2.0 for dataset fields. The POP record is dated 4 December 2026. The snapshot uses only reviewed factual fields. [Dataset and licence](https://www.data.gouv.fr/datasets/musees-de-france-base-museofile), [Museum record](https://pop.culture.gouv.fr/notice/museo/M0867) |
| Ville d’Antibes | Albert Camus and Les Semboules library names, types and locality | Etalab Open Licence 2.0. Catalogue dated 13 July 2022 with irregular updates. The official CASA directory corroborates the two identities. [Dataset and licence](https://www.data.gouv.fr/datasets/mediatheques-a-antibes), [CASA directory](https://www.agglo-sophiaantipolis.fr/sortir-et-decouvrir/la-culture-pour-tous/le-reseau-des-mediatheques/le-reseau-des-mediatheques) |
| TER and SNCF Gares & Connexions | Antibes and Juan-les-Pins rail station identities, Antibes bus interchange and footbridge access | Individual public observations. The release view omits these fields pending reusable structured-source evidence. The operator page is the access reference. [Antibes](https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/gares/antibes-87757674), [Juan-les-Pins](https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/gares/juan-les-pins-87757666), [Interchange](https://www.garesetconnexions.sncf/fr/gares-services/antibes/intermodalites/pole-echanges) |
| SNCF static station data and CASA Envibus GTFS | Registered follow-up sources | Structured rows were unavailable under Cloud network policy. ODbL terms and any applicable conditions need review before use in the release view. [SNCF station dataset](https://www.data.gouv.fr/datasets/gares-de-voyageurs-1), [Envibus catalogue](https://transport.data.gouv.fr/datasets/arrets-horaires-et-parcours-theoriques-des-bus-du-reseau-des-transports-publics-envibus) |

The pilot omits coordinates pending verified structured rows. It carries no vehicle departures, fares, opening times or walking durations. The editorial component is an ordered list of references. It asserts no route viability, service or admission.

## Import, identity and freshness

IDs use `kind:namespace:key`. Keep the assigned key when display names change. Insee and Muséofile use publisher IDs. TER station keys use stable identifiers shown in the station URLs. Project-assigned keys cover libraries, interchange, transfer and editorial entities. Names retain accents and use NFC and normalized whitespace. Locales are independent facts. The pilot uses French proper names, with a separate English title on the editorial component. Coordinates use WGS84 longitude then latitude, with range checks and six-decimal normalization.

Facts retain source ID, URL, observation date, publisher update date when known, exclusive expiry, confidence, attribution and licence. Exact same-day duplicates collapse per entity, field and source. Conflicting same-day duplicates or disagreements between active sources fail the build for review. Different IDs are never matched by name or proximity. Later observations supersede older observations from the same source per field. When the most recent observation expires, that source's older value stays omitted. Unknown entity references fail validation. Dependencies with expired or future evidence are omitted along with entities requiring them.

Dates use the explicit calendar date passed to `--as-of`. Source end dates can shorten the following default windows from observation. Expiry starts on the listed date. Stable reference facts use a documented observation date and no blanket expiry.

| Field | Default days |
| --- | ---: |
| Timetable reference link | 2 |
| Fare | 7 |
| Opening-hours reference link | 14 |
| Access reference link | 90 |
| Address | 365 |

Only source-allowed, high-confidence fields with verified Etalab 2.0 rights pass the eligible projection. It also checks required fields and dependencies again after filtering. The model rejects images and other fields outside the schema. An image would require a separate asset rights review and a future schema change. No external text or media are copied into site assets.

To build from a local copy of the reviewed Insee edition rather than the pilot commune transcription:

```sh
python3 -B _tourism/pipeline.py build --as-of 2026-12-14 \
  --insee-csv /path/to/v_commune_2026.csv --insee-observed-on 2026-12-14
```

Replace the observation date with the date you acquired that snapshot. There is a separate opt-in fetch for the fixed, credential-free Insee URL. Use it only where that endpoint is permitted:

```sh
python3 -B _tourism/pipeline.py refresh-insee --cache "$work/insee-cache"
```

In a permitted environment, the command returns the saved CSV path, SHA-256 and observation date for replay. It reuses a 24-hour cache and uses ETag or Last-Modified for conditional requests. The per-cache lock serializes refreshes and enforces at least two seconds between request starts. Retries are bounded to three attempts with backoff. Longer Retry-After delays are recorded and deferred. Failed downloads leave the prior valid snapshot available for deliberate offline replay. Cache paths and generated output belong outside the site checkout. No file-endpoint quota was verified. The pacing above is an Apart limit. Other source observations are manual and have no automatic fetch.

Cloud's live Insee attempt returned HTTP 403 at the proxy tunnel. The offline tests exercise the documented CSV shape and local CLI import, conditional requests, bounded retries, cache hits, denial handling and preservation of the prior cache. Real Insee download and the SNCF and Envibus structured imports remain unverified. No source access policy was changed.

## Site artifact and rollback

GitHub reports branch-based Pages publishing from `main:/`. All Mission C data, code, fixtures and notes are under `_tourism/`, which the default Pages Jekyll build skips. Git's static archives also exclude the directory via `.gitattributes`. To compare the actual archive contents without publishing anything:

```sh
mkdir "$work/base" "$work/candidate"
git archive 34b403a32a2dccdf159f692f2252c99636d1339e | tar -xf - -C "$work/base"
git archive HEAD | tar -xf - -C "$work/candidate"
diff -rq "$work/base" "$work/candidate"
```

The archive check should emit no differences. The current deployment needs no rollback because the work is isolated to this branch. Closing the draft retires the candidate. Replay with the prior Git revision and the same as-of date to recover its output. [GitHub Pages file exclusions](https://docs.github.com/en/pages/setting-up-a-github-pages-site-with-jekyll/about-github-pages-and-jekyll)
