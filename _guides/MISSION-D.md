# Mission D · FR/EN traveller guides

**Review · steps 25–32.** The preview is an offline, noindex build. The current release manifest approves zero new indexable routes. The primary beach comparison is blocked on the verified workbook bytes and the reviewed column map.

## Traveller questions and evidence

The supplied Search Console baseline covers 13 September to 12 December 2026. It records 78 Web impressions and zero clicks. This sample does not establish demand for any guide family. The ranking below gives priority to the owner's request and the available evidence.

| Priority | Traveller question | Evidence and decision |
| --- | --- | --- |
| 1 | Which public beach should my family consider, given its sector and documented facilities? | The [Ville d’Antibes dataset](https://www.data.gouv.fr/datasets/plages-dantibes-juan-les-pins) documents management, location and equipment. One comparison with both languages can help readers shortlist sectors before enquiring about a stay. The workbook is blocked in this environment, so no beach pages or claims are emitted. |
| 2 | Should I look up a museum or a library visit in Antibes? | Mission C supplies three eligible identities and the museum’s address. The preview groups the museum and two libraries, links to provenance, and explains which visit conditions to check. [Muséofile record](https://pop.culture.gouv.fr/notice/museo/M0867) · [Antibes library dataset](https://www.data.gouv.fr/datasets/mediatheques-a-antibes) |
| 3 | How can I plan a car-free visit? | Mission C's station and transfer observations are reference-only. The build omits the family until reusable transport evidence supports the question. |

The culture preview is a distinct visitor planning comparison alongside the existing apartment About page. It gives the Musée Picasso’s address and names both libraries. It omits opening hours, travel times, admission, transport and claims about access or events. The beach schema allows stable place identifiers, documented sectors, toilets and showers. It treats blank cells as unknown and omits patrol times, rates, accessibility guarantees and journey times. The renderer keeps source credits for each record.

## Workbook handoff

The [official XLSX resource](https://static.data.gouv.fr/resources/plages-dantibes-juan-les-pins/20260729-075953/antibes-plages.xlsx) returned HTTP 403 in Cloud. The expected SHA-256 `c380732ebaf21bf566a754be563bef36cd96321fcde129985b65e7881ea31e73` and 39 non-empty rows after the header are supplied verification from the reviewing session. The Cloud run could not verify either against the real bytes. The catalogue lists the [Ville d’Antibes and Open Licence 2.0](https://www.data.gouv.fr/datasets/plages-dantibes-juan-les-pins). Published rows would carry the credit **Source : Ville d’Antibes, disponible sur data.gouv.fr, mise à jour du 29 juillet 2026**.

The optional importer reads a local workbook with `openpyxl` 3.1.5. It requires the pinned SHA and row count, caps archive and sheet sizes, rejects DTDs and active workbook components, rejects formulas in mapped cells, and emits only the five reviewed column types. It requires a separate explicit JSON map after source inspection. The map contains `sheet`, `header_row`, `columns` (keys `name.fr`, `sector`, `management`, `toilets`, `showers` and exact header values), `public_values`, `facility_values` (exact `present` and `absent` token lists), and `ids` (reviewed stable IDs keyed by sector then beach name). Multiple records are allowed in a sector. Unmapped management tokens are never interpreted as public. An unmapped nonblank facility value on a public row fails the import. A missing documented sector or stable ID requires review.

Once the file is available through approved access, inspect the workbook and record the map, run the importer, and review the coverage report. The gate requires enough properly sourced public records in at least two documented sectors, plus separate editorial and search release approval. The synthetic importer tests do not stand in for this source review.

## Reproduce

From the repository root with Python 3.10+, openpyxl 3.1.5, and Playwright/Chromium for the browser checks:

```sh
apart_guides=$(mktemp -d)
python3 -B -m unittest discover -s _tourism -v
python3 -B -m unittest discover -s _guides -p test_guides.py -v
python3 -B _guides/build.py --as-of 2026-12-14 --output "$apart_guides/site"
python3 -B _guides/build.py --as-of 2026-12-14 --preview --output "$apart_guides/preview"
python3 -B _guides/build.py --as-of 2026-12-14 --preview --output "$apart_guides/replay"
diff -rq "$apart_guides/preview" "$apart_guides/replay"
python3 -B _guides/browser_checks.py "$apart_guides/preview" --screenshots "$apart_guides/screens"
```

The two preview entry points are `/guides/antibes-museum-and-libraries.html` and `/fr/guides/musee-et-mediatheques-antibes.html`. The preview adds a link from About, reciprocal language navigation, and the existing localized enquiry call to action. The build uses the live menu and contact shortcuts and leaves the copied enquiry script intact. The browser checks intercept requests and never submit the form.

To exercise the real workbook after a successful download and review, add `--beach-workbook /path/to/antibes-plages.xlsx --beach-map /path/to/reviewed-map.json` to the preview command. Keep the workbook and reviewer output outside the public site checkout.

## Publication gates and merge order

- [families.json](families.json) fixes intent, parent, selector, layout, bilingual copy, routes and evidence requirements. A family needs distinct copy in both languages and sufficient fresh eligible facts. Route and alias collisions, duplicate intent and identical selectors are rejected. Alias redirects are generated only for a released family.
- Preview emits sufficiently evidenced pages with `noindex`, ordinary language and parent links, and no canonical tags, hreflang or sitemap entries for draft routes. Production output remains byte-for-byte the existing static site unless `--release`, both manifest approvals and the evidence thresholds agree. An approved release emits self-canonicals, reciprocal in-page hreflang, parent and related links, and canonical-only sitemap entries together. [Localized version guidance](https://developers.google.com/search/docs/specialty/international/localized-versions)
- The draft stacks on [Mission C PR #4](https://github.com/antibes-apart/apart/pull/4) at `198aecb75400f08611c839d77c29ce2b558b728c`; it incorporates Apart main `c25a5237c2192622bb07d44fe194e2feefcf6ccf`. Review C first. If C is accepted into main, retarget or rebase this draft and rerun the archive and browser checks before considering release. The C reference snapshot retains its original checksum. Guide code and preview inputs are under underscore directories excluded from the production site and the Git static export.
- The new tests prove reproducibility and that one added eligible source record updates only the two existing language pages. Releasing a guide family is a future, separate decision. This work builds only local and GitHub review artifacts.
