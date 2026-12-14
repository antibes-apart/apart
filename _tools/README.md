# Apart Antibes trip-planning tools

Review only. The generator writes a disposable site outside the checkout. Its homepage and About include four tool links. No tool path or asset is in the published tree, Git archive or sitemap. The preview uses the same localized enquiry links as the guide pages.

| Tool | English | French |
| --- | --- | --- |
| Itinerary | `/tools/itinerary.html` | `/fr/outils/itineraire.html` |
| Whole-stay budget | `/tools/holiday-budget.html` | `/fr/outils/budget-vacances.html` |

## Input and output contract

The version 1 page payload provides the tool ID, language, copy, approved route IDs and category IDs. A single browser module calls the pure model functions. DOM output uses localized text nodes and copies the already rendered route cards. There is no form submission, analytics, URL state, storage or itinerary/budget transfer to the enquiry form.

| Tool | Inputs | Outputs |
| --- | --- | --- |
| Itinerary | One to three full outing days, local or varied pace, general/family preference, optional first full outing date | Numbered days, optional civil dates, route IDs or a free day, and checks for breaks, families, operators and facilities |
| Budget | EUR amounts per party and stay, by accommodation, transport, activities, meals and extras. Decimal comma or point is accepted. Blank means unknown and explicit zero means no cost. | Per-category values in integer cents, known subtotal when at least one cost is known, full total only when every value is known, or field errors |

Dates use Antibes civil days. The model adds calendar days using UTC arithmetic to avoid DST shifts. Dates do not drive fares, opening hours, timetable lookup, check-in or availability. The print layouts hide contact controls and preference fields. The planner accepts no personal fields. The budget printout can include only the costs entered for the calculation. Visitors can use their browser's print-to-PDF option to share their selected output.

The dated, pre-rendered starter plans and printable budget worksheet remain usable with JavaScript disabled. Date-labelled custom itineraries and calculations require JavaScript. An old offline snapshot without scripting still shows its evidence review date and source-check guidance.

## Evidence and rebuilds

The selected stops reference existing IDs in `_guides/car-free.json`. The builder uses the guide renderer's typed validation, eligible tourism projection, dated operator evidence and shared route card. It copies the published guides byte-for-byte so updates in a preview cannot overwrite live advice. The preview reads only committed snapshots and performs no network fetches. A builder run fails closed for itinerary content when any chosen stop is ineligible, missing or stale. The enhanced planner also drops expired starter content at runtime using the Europe/Paris day. Re-review operator statements and eligible records before regenerating a preview outside the 120-day evidence window.

There are no lodging tariffs or published cost ranges in the verified route catalogue. The calculator starts with blank costs and estimates neither prices nor dates. Unknown categories remain unknown. Genuine future tariffs would need currency, scope, applicability, source and review dates before use.

## Replay

From the checkout with Python, Node, Playwright and Chromium available:

```sh
apart_tools=$(mktemp -d)
python3 -B _tools/build_tools.py --as-of 2026-12-14 --output "$apart_tools/site"
python3 -B -m unittest discover -s _tools -v
TZ=Pacific/Honolulu node --test _tools/test_model.mjs
python3 -B _tools/browser_tools.py "$apart_tools/site" --screenshots "$apart_tools/screens"
python3 -m http.server --bind 127.0.0.1 --directory "$apart_tools/site" 3000
```

Open `/` or `/about.html` and choose a tool under Travel tools. CI saves the static preview and screenshots as a review artifact. The browser suite allows same-origin GETs only and enters both languages via site navigation at 320, 390 and 1280 pixels. It checks keyboard enquiry navigation, JavaScript-disabled fallbacks, print rendering, query isolation and expired-source handling. CI also compares the public export and regenerated release against production main `7543d758f40185270dc8cfc9bc5f9ec9381ad316`.
