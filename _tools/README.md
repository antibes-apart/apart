# Apart Antibes trip-planning tools

The generator writes a site outside the checkout. Home and About link to the four localized tools. The default build keeps these pages noindex. The owner-approved release build emits self-canonicals, reciprocal FR/EN alternates and four sitemap entries. Production uses checked-in static files and the existing GitHub Pages workflow. The tools use the same localized enquiry links as the guide pages.

| Tool | English | French |
| --- | --- | --- |
| Itinerary | `/tools/itinerary.html` | `/fr/outils/itineraire.html` |
| Whole-stay budget | `/tools/holiday-budget.html` | `/fr/outils/budget-vacances.html` |

## Input and output contract

The version 1 page payload provides the tool ID, language, copy, approved route IDs and category IDs. A single browser module calls the pure model functions. DOM output uses localized text nodes and copies the already rendered route cards. There is no form submission, analytics, URL state, storage or itinerary/budget transfer to the enquiry form. Tool navigation sends no referrer.

| Tool | Inputs | Outputs |
| --- | --- | --- |
| Itinerary | One to three full outing days, local or varied pace, general/family preference, optional first full outing date | Numbered days, optional civil dates, route IDs or a free day, and checks for breaks, families, operators and facilities |
| Budget | EUR amounts per party and stay, by accommodation, transport, activities, meals and extras. Decimal comma or point is accepted. Blank means unknown and explicit zero means no cost. | Per-category values in integer cents, known subtotal when at least one cost is known, full total only when every value is known, or field errors |

Dates use Antibes civil days. The model adds calendar days using UTC arithmetic to avoid DST shifts. Dates do not drive fares, opening hours, timetable lookup, check-in or availability. The print layouts keep the itinerary or budget result and omit contact controls and preference fields. The itinerary rechecks source freshness when printing. The planner accepts no personal fields. The budget printout can include only the costs entered for the calculation. Visitors can use their browser's print-to-PDF option to share their selected output.

The dated, pre-rendered starter plans and printable budget worksheet remain usable with JavaScript disabled or when the enhancement script fails to load. Date-labelled custom itineraries and calculations require JavaScript. An old offline snapshot without scripting still shows its evidence review date and source-check guidance.

## Evidence and rebuilds

The selected stops reference existing IDs in `_guides/car-free.json`. The builder uses the guide renderer's typed validation, eligible tourism projection, dated operator evidence and shared route card. It copies the published guides byte-for-byte so updates in a preview cannot overwrite live advice. The build reads only committed snapshots and performs no network fetches. A release build requires current starter evidence. A builder run fails closed for itinerary content when any chosen stop is ineligible, missing or stale. The enhanced planner also drops expired starter content at runtime using the Europe/Paris day. Re-review operator statements and eligible records before regenerating a preview outside the 120-day evidence window.

There are no lodging tariffs or published cost ranges in the verified route catalogue. The calculator starts with blank costs and estimates neither prices nor dates. Unknown categories remain unknown. Genuine future tariffs would need currency, scope, applicability, source and review dates before use.

## Replay

From the checkout with Python, Node, Playwright and Chromium available:

```sh
apart_tools=$(mktemp -d)
python3 -B _tools/build_tools.py --as-of 2026-12-15 --output "$apart_tools/site"
python3 -B -m unittest discover -s _tools -v
TZ=Pacific/Honolulu node --test _tools/test_model.mjs
python3 -B _tools/browser_tools.py "$apart_tools/site" --screenshots "$apart_tools/screens"
python3 -m http.server --bind 127.0.0.1 --directory "$apart_tools/site" 3000
```

Open `/` or `/about.html` and choose a tool under Travel tools. CI saves the static release candidate, screenshots and tagged sample PDFs as a review artifact. The browser suite allows same-origin GETs only and enters both languages via site navigation at 320, 390 and 1280 pixels. It checks keyboard enquiry navigation, JavaScript-disabled fallbacks, print rendering, query isolation and expired-source handling. CI verifies that the approved release adds four pages and three assets, with generated discovery and sitemap blocks as the only changes to existing public files. The regenerated tools and guides must each reproduce the checked-in release. To recreate that output, add `--release` to the build command. To test a reachable custom domain with read-only requests, run `python3 -B _tools/browser_tools.py --live`.

## Release-readiness evidence

The skip link, planner shortcut and result heading provide direct keyboard navigation. Chromium exposes localized form labels and error descriptions in its accessibility tree. Invalid input returns focus to the field, while recalculation moves focus to the result heading. A persistent polite status reports invalidated results and stale route data. This covers observed browser accessibility behaviour. VoiceOver, NVDA and TalkBack speech output still require a manual device check.

The browser suite verifies the same routes with and without JavaScript, samples tagged PDFs, and checks cold loads at 400 kbps down with 400 ms latency. It caps the tool load at 48 KiB of uncompressed same-origin response bodies and verifies the worksheet and starter fallback when the French enhancement script is blocked. This is an emulation, so the measurements do not describe production or real mobile networks.

The review ZIP includes four example PDFs with synthetic inputs. Visitors' output stays in their browser. Use browser print-to-PDF for intentional sharing. The tools do not add a share URL, automatic clipboard write or external sharing service.
