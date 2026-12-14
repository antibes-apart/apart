# Mission D · Public beaches in Antibes and Juan-les-Pins

**Beach release candidate · steps 25–32.** The FR/EN comparator compares documented facilities across two sectors. The scoped release generates exactly two new guide URLs and adds them to About and the sitemap.

## What the comparison covers

The reviewing session downloaded the [official Ville d’Antibes XLSX](https://static.data.gouv.fr/resources/plages-dantibes-juan-les-pins/20260729-075953/antibes-plages.xlsx), matched SHA-256 `c380732ebaf21bf566a754be563bef36cd96321fcde129985b65e7881ea31e73` and reviewed `sheet1.xml`. The first Cloud run could not fetch the binary. This revision takes the reviewed dated [seven-column projection](../_tourism/beaches-public.json) as its offline input. It does not fetch the workbook. The exact original strings and blanks are preserved in that file.

Of 39 named worksheet rows, 18 are explicitly public after whitespace normalization and 21 were reviewed as conceded. The preview uses only the 18 public entries: seven marked Antibes and 11 marked Juan-les-Pins. These are source entries. Named sections such as La Salis 1 and 2 and the two Lutetia entries remain separate. Sector labels follow the workbook. The Garoupe entry stays in its documented Juan-les-Pins group and has a separate visitor note identifying the Cap d’Antibes. The note links to the [municipal reference](https://www.antibes-juanlespins.com/information/actualites/le-stationnement-ameliore-a-la-garoupe) and carries no dated access claim. The build makes no distinct-beach count.

| Worksheet column | Preview use |
| --- | --- |
| C · Name | Source name, with surrounding whitespace removed for display |
| D · Public status | Include only explicitly public entries |
| I · Sector | Group under the documented sector |
| L · Access, M · Label | Show a dated indication when documented, with a caveat about current access |
| O · Showers | Display the reported number |
| P · Toilets | Distinguish `WC chimique`, listed toilets of unspecified type, and unreported cells |

Blank facility cells remain unreported. The comparison omits prices, hours, seasons, schedules, location coordinates, contact details and accessibility guarantees. Both versions carry **Source : Ville d’Antibes, disponible sur data.gouv.fr, mise à jour du 29 juillet 2026** and link to the [publisher catalogue and Open Licence 2.0](https://www.data.gouv.fr/datasets/plages-dantibes-juan-les-pins).

The supplied Search Console baseline of 78 Web impressions and zero clicks from 13 September to 12 December 2026 does not establish demand for this family. The comparison was selected because the owner prioritized it and the public licensed rows support a useful family outing decision. The culture comparator is a reusable-renderer test fixture. Reference-only transport records remain outside the guide.

## Reproduce the preview

From the repository root with Python 3.10+, openpyxl 3.1.5 for optional workbook replay and XLSX fixture tests, and Playwright/Chromium for the browser checks:

```sh
apart_guides=$(mktemp -d)
python3 -B -m unittest discover -s _tourism -v
python3 -B -m unittest discover -s _guides -p test_guides.py -v
python3 -B _guides/build.py --as-of 2026-12-14 --output "$apart_guides/site"
python3 -B _guides/build.py --as-of 2026-12-14 --preview --output "$apart_guides/preview"
python3 -B _guides/build.py --as-of 2026-12-14 --preview --output "$apart_guides/replay"
diff -rq "$apart_guides/preview" "$apart_guides/replay"
python3 -B _guides/browser_checks.py "$apart_guides/preview" --screenshots "$apart_guides/screens"
python3 -B _guides/build.py --as-of 2026-12-14 --release --output "$apart_guides/release"
python3 -B _guides/browser_checks.py "$apart_guides/release" --release
```

The noindex preview routes are `/guides/antibes-public-beach-facilities.html` and `/fr/guides/plages-publiques-antibes-equipements.html`. About links to both in preview. Each has an in-page sector selector, a reciprocal language link and the existing localized enquiry destination. Chromium tests use loopback, block external calls and never submit the form.

If the exact binary becomes available in an approved local environment, add `--beach-workbook /path/to/antibes-plages.xlsx` to the same preview command. The optional check verifies the hash and compares the extracted public cells and total named row count against the reviewed projection. The reader uses the first worksheet's pinned column positions, bounds archive sizes, and rejects XML DTDs, active content and formulas in projected cells. The real workbook has not been replayed by this Cloud environment. Fixture tests exercise these checks without sending requests.

## Release gates and merge order

The default output stays byte-for-byte the existing static site. The generator emits indexable files only with both manifest approvals, fresh licensed evidence, and a deliberate `--release` invocation. This approved comparator checks in four generated files: the two guide pages, About, and the sitemap. Managed blocks let the generator recreate the release from this checkout without duplicating links or sitemap entries. Preview pages omit canonical, hreflang and sitemap entries. Release mode adds self-canonicals, reciprocal hreflang, parent discovery and canonical-only sitemap entries together. Tests also cover stale and missing evidence, collisions, replay, and incremental enrichment of the two existing language pages from one added eligible record. [Localized version guidance](https://developers.google.com/search/docs/specialty/international/localized-versions)

[Mission C PR #4](https://github.com/antibes-apart/apart/pull/4) was integrated first at `6bafe7ccd9fd659f25765091e344d2ab804e3fba` with an unchanged static export. [PR #11](https://github.com/antibes-apart/apart/pull/11) is rebased on that merge. GitHub Pages uses the existing main-branch source. The source and generator directories are excluded from the production site. The CI workflow only checks and packages the preview. It does not configure or deploy Pages.
