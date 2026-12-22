from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

from build import ORIGIN, build, eligible_data, parse_date, site_manifest
from test_guides import tree

FRESH = "2026-12-16"
STALE = "2027-01-13"


def sitemap(root):
    return [entry.text for entry in ElementTree.parse(root / "sitemap.xml").findall(".//{*}loc")]


class TravelGuideTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = site_manifest()
        self.routes = self.manifest["travel_release"]["routes"]
        self.paths = {route[1:] for pair in self.routes.values() for route in pair.values()}
        self.paths.update(page["route"][1:] for page in self.manifest["semantic_navigation"]["hubs"][0]["locales"].values())
        self.paths.update(page["route"][1:] for plan in self.manifest["stay_itineraries"]["plans"] for page in plan["locales"].values())

    def generate(self, name, day=FRESH, *, preview=False, manifest=None):
        output = self.root / name
        report = build(output, self.manifest if manifest is None else manifest, eligible_data(parse_date(day)),
                       preview=preview, release_requested=not preview, render_pages=True)
        return output, report

    def test_exact_candidate_and_reciprocal_links_preserve_other_public_files(self):
        baseline = deepcopy(self.manifest)
        baseline.pop("travel_release")
        base, _ = self.generate("base", manifest=baseline)
        fresh, _ = self.generate("fresh")
        stale, _ = self.generate("stale", STALE)
        old, new = tree(base), tree(fresh)
        self.paths.update(p["route"][1:] for item in self.manifest["stay_decisions"]["pages"] for p in item["locales"].values())
        self.paths.update(p["route"][1:] for p in self.manifest["transport_decisions"]["decision"]["locales"].values())
        self.paths.update(p["route"][1:] for item in self.manifest["event_stay"]["pages"] for p in item["locales"].values())
        self.paths.update(p["route"][1:] for p in self.manifest["beach_choices"]["page"]["locales"].values())
        self.paths.update(p["route"][1:] for item in self.manifest["destination_choices"]["destinations"] for p in item["locales"].values())
        self.paths.update(p["route"][1:] for p in self.manifest["seasonal_stays"]["page"]["locales"].values())
        self.assertEqual(len(self.paths), 122)
        self.assertEqual(set(new) - set(old), self.paths)
        self.assertEqual({key for key in old if old[key] != new[key]}, {"about.html", "sitemap.xml",
            "guides/nice-airport-to-antibes-by-train.html", "fr/guides/aeroport-nice-antibes-en-train.html",
            "guides/antibes-public-beach-facilities.html", "fr/guides/plages-publiques-antibes-equipements.html",
            "guides/antibes-without-car.html", "fr/guides/antibes-sans-voiture.html",
            "guides/french-riviera-without-car-ter.html", "fr/guides/cote-azur-sans-voiture-ter.html",
            "guides/jazz-a-juan-visit.html", "fr/guides/jazz-a-juan-depuis-antibes.html",
            "guides/voiles-antibes-visit.html", "fr/guides/voiles-antibes-depuis-antibes.html",
            "guides/mipim-cannes-from-antibes.html", "fr/guides/mipim-cannes-depuis-antibes.html",
            "guides/cannes-lions-from-antibes.html", "fr/guides/cannes-lions-depuis-antibes.html",
            "guides/grasse-expo-rose-visit.html", "fr/guides/grasse-expo-rose-depuis-antibes.html",
            "guides/french-riviera-museum-weekend.html", "fr/guides/week-end-aux-musees-cote-azur.html"})
        # The historical no-travel export has no seasonal hub; only its exact link is absent.
        from re import subn
        for path in ("guides/grasse-expo-rose-visit.html", "fr/guides/grasse-expo-rose-depuis-antibes.html"):
            normalized, count = subn(rb'<section class="annual-planning">.*?</section>', b"", new[path])
            self.assertEqual(count, 1)
            self.assertEqual(normalized, old[path])
        # The annual museum event has reciprocal links to three later travel owners.
        from html import escape
        event = next(e for e in self.manifest["annual_events"]["events"] if e["id"] == "riviera-museum-weekend")
        for lang, page in event["locales"].items():
            path = page["route"][1:]
            current = new[path]
            for owner in event["links_from"]:
                source = self.manifest["travel_guides"]["guides"][owner]["locales"][lang]
                block = f'<p class="trip-option"><a href="{source["route"]}">{escape(source["title"])}</a></p>'.encode()
                self.assertEqual(current.count(block), 1)
                current = current.replace(block, b"")
            self.assertEqual(current, old[path])
        self.assertCountEqual(sitemap(fresh), sitemap(base) + [f"{ORIGIN}/{path}" for path in self.paths])
        self.assertCountEqual(sitemap(fresh), sitemap(stale))
        for pair in self.routes.values():
            for lang, route in pair.items():
                html = (stale / route[1:]).read_text()
                self.assertIn(f'<html lang="{lang}">', html)
                self.assertNotIn("noindex", html)
                self.assertIn(f'rel="canonical" href="{ORIGIN}{route}"', html)
                self.assertIn(f'href="{route}"', (fresh / "about.html").read_text())
                for code, alternate in pair.items():
                    self.assertIn(f'hreflang="{code}" href="{ORIGIN}{alternate}"', html)

    def test_preview_has_noindex_and_no_sitemap_additions(self):
        self.manifest["travel_preview"] = True
        preview, _ = self.generate("preview", preview=True)
        replay, _ = self.generate("replay", preview=True)
        self.assertEqual(tree(preview), tree(replay))
        for path in self.paths:
            html = (preview / path).read_text()
            self.assertIn("noindex,follow", html)
            self.assertNotIn('rel="canonical"', html)
            self.assertNotIn(f"{ORIGIN}/{path}", sitemap(preview))

    def test_expiry_is_independent_and_historical_climate_remains(self):
        fresh, _ = self.generate("fresh")
        coast_stale, _ = self.generate("coast-stale", "2026-12-23")
        all_stale, _ = self.generate("all-stale", STALE)
        april = "guides/antibes-in-april.html"
        coast = "guides/cap-antibes-coastal-path.html"
        biot = "guides/day-trip-biot-from-antibes.html"
        for directory in (fresh, coast_stale, all_stale):
            self.assertIn("1991–2020", (directory / april).read_text())
            self.assertIn("14.1 °C", (directory / april).read_text())
        self.assertIn("31 May 2027", (fresh / coast).read_text())
        self.assertIn("31 May 2027", (coast_stale / coast).read_text())
        self.assertNotIn("31 May 2027", (all_stale / coast).read_text())
        self.assertIn("Line 10", (coast_stale / biot).read_text())
        self.assertNotIn("Line 10", (all_stale / biot).read_text())
        self.assertIn("demonstrations", (all_stale / biot).read_text())
        self.assertNotIn("1991–2020", (all_stale / biot).read_text())

    def test_separate_coastal_works_and_fort_approach_expire_independently(self):
        fresh, _ = self.generate("orders")
        after_works, _ = self.generate("after-works", "2026-12-19")
        after_review, _ = self.generate("after-review", "2026-12-23")
        renewed_review_ended, _ = self.generate("renewed-review-ended", "2027-01-13")
        coast = "guides/cap-antibes-coastal-path.html"
        fort = "guides/fort-carre-antibes.html"
        self.assertIn("through 18 December 2026", (fresh / coast).read_text())
        self.assertNotIn("through 18 December 2026", (after_works / coast).read_text())
        self.assertIn("31 May 2027", (after_works / coast).read_text())
        self.assertIn("31 May 2027", (after_review / coast).read_text())
        self.assertNotIn("31 May 2027", (renewed_review_ended / coast).read_text())
        self.assertIn("works order for circulation", (after_works / fort).read_text())
        self.assertNotIn("works order for circulation", (after_review / fort).read_text())
        self.assertIn("order 3417/26", (after_review / fort).read_text())
        self.assertNotIn("order 3417/26", (renewed_review_ended / fort).read_text())
        self.assertIn("31 May 2027", (after_review / "guides/antibes-in-april.html").read_text())
        self.assertNotIn("31 May 2027", (renewed_review_ended / "guides/antibes-in-april.html").read_text())
        self.assertIn("regular Monday closure", (after_review / fort).read_text())

    def test_source_change_affects_only_two_language_owners(self):
        before, _ = self.generate("before", "2026-12-17")
        self.manifest["travel_guides"]["sources"]["biot-bus"]["expires_on"] = FRESH
        after, _ = self.generate("after", "2026-12-17")
        unaffected, _ = self.generate("same-day", "2026-12-17", manifest=site_manifest())
        self.assertEqual(tree(before), tree(unaffected))
        actual = {name for name, content in tree(after).items() if content != tree(unaffected)[name]}
        self.assertEqual(actual, {route[1:] for route in self.routes["biot"].values()})
        self.assertIn("Verrerie du Val de Pome", (after / "guides/day-trip-biot-from-antibes.html").read_text())


    def test_followup_market_exception_withdraws_and_regular_policy_remains(self):
        before, _ = self.generate("holiday", "2026-12-21")
        after, _ = self.generate("after-holiday", "2026-12-22")
        expired, _ = self.generate("expired", STALE)
        for locale, path in self.routes["antibes-provencal-market"].items():
            page = path[1:]
            self.assertIn("21 December 2026" if locale == "en" else "21 décembre 2026",
                          (before / page).read_text())
            self.assertNotIn("21 December 2026" if locale == "en" else "21 décembre 2026",
                             (after / page).read_text())
            self.assertIn("September through May" if locale == "en" else "septembre à mai",
                          (after / page).read_text())
            self.assertNotIn("September through May" if locale == "en" else "septembre à mai",
                             (expired / page).read_text())

    def test_february_open_climate_survives_expiry_without_festival_dates(self):
        fresh, _ = self.generate("feb-fresh")
        stale, _ = self.generate("feb-stale", STALE)
        path = self.routes["antibes-month-2"]["en"][1:]
        self.assertIn("from 9 to 28 February", (fresh / path).read_text())
        self.assertNotIn("from 9 to 28 February", (stale / path).read_text())
        self.assertIn("9.8 °C", (stale / path).read_text())
        self.assertIn("53.6 mm", (stale / path).read_text())


    def test_comparison_balanced_distinct_and_owner_transparent(self):
        fresh, _ = self.generate("comparison")
        for key in ("antibes-vs-nice", "antibes-vs-cannes", "antibes-vs-juan-les-pins",
                    "antibes-vs-menton", "antibes-vs-monaco"):
            for locale, path in self.routes[key].items():
                html = (fresh / path[1:]).read_text()
                self.assertIn('class="stay-comparison"', html)
                self.assertIn("published by the owner" if locale == "en" else "publié par le propriétaire", html)
                self.assertIn("Central Antibes" if locale == "en" else "Centre d’Antibes", html)
                self.assertIn("data-enquiry-surface", html)
        self.manifest["travel_guides"]["guides"]["antibes-vs-cannes"]["sections"][0]["axis"] = "score"
        with self.assertRaisesRegex(ValueError, "comparison axis"):
            self.generate("invalid-axis")


    def test_eastern_comparisons_keep_distinct_choices_without_stale_transport_claims(self):
        fresh, _ = self.generate("east-fresh")
        stale, _ = self.generate("east-stale", STALE)
        for key, stays, access in (
            ("antibes-vs-menton", "Garavan gardens", "town-centre station"),
            ("antibes-vs-monaco", "cross-border train return", "station has different exits"),
        ):
            path = self.routes[key]["en"][1:]
            old = (fresh / path).read_text()
            new = (stale / path).read_text()
            self.assertIn(stays, old)
            self.assertIn(stays, new)
            self.assertIn(access, old)
            self.assertNotIn(access, new)

    def test_invalid_routes_and_sources_fail_closed(self):
        self.routes["biot"]["en"] = self.routes["grasse"]["en"]
        with self.assertRaisesRegex(ValueError, "pin the exact canonical"):
            self.generate("bad")
        self.manifest = site_manifest()
        self.manifest["travel_guides"]["sources"]["biot-bus"]["url"] = "https://unreviewed.example.org/bus"
        with self.assertRaisesRegex(ValueError, "Unofficial travel source"):
            self.generate("unofficial")
