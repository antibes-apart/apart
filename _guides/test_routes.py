from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML

from build import ORIGIN, SITE, baseline_content, build, eligible_data, site_manifest, validate_manifest
from test_guides import tree

AS_OF = date(2026, 12, 15)


class CarFreeTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.data = eligible_data(AS_OF)
        self.families = {family["id"]: family for family in self.manifest["families"]
                         if family["template"] == "route-guide"}
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name)

    def test_three_distinct_noindex_pairs_from_the_existing_about_entry(self):
        self.assertEqual(set(self.families), {"antibes-car-free", "riviera-ter-day-trips", "nice-airport-antibes-train"})
        path = self.output / "preview"
        report = build(path, self.manifest, self.data, preview=True)
        parent = (path / "about.html").read_text()
        contents = tree(path)
        self.assertEqual(len({file for file in contents if "/guides/" in "/" + file}), 8)
        snippets = {
            "antibes-car-free": ("Port Vauban", "Gravette", "Ponteil", "antibes-juan-les-pins-pour-un-tourisme-durable"),
            "riviera-ter-day-trips": ("Cannes", "Nice-Ville", "Monaco–Monte-Carlo", "Menton", "/antibes/menton"),
            "nice-airport-antibes-train": ("Terminal 1 / Terminal 2", "Grand-Arénas", "Nice Saint-Augustin",
                                          "/acces/trains", "/horaires/nice/antibes"),
        }
        for key, family in self.families.items():
            self.assertTrue(report[key]["emitted"])
            for locale, entry in family["locales"].items():
                with self.subTest(family=key, locale=locale):
                    html = (path / entry["route"].lstrip("/")).read_text()
                    counterpart = family["locales"]["fr" if locale == "en" else "en"]["route"]
                    self.assertIn(f'href="{counterpart}"', html)
                    self.assertIn(f'href="{entry["route"]}"', parent)
                    self.assertIn(f'<html lang="{locale}">', html)
                    self.assertIn('content="noindex,follow"', html)
                    self.assertNotIn("hreflang=", html)
                    self.assertNotIn('rel="canonical"', html)
                    self.assertNotIn(entry["route"].encode(), contents["sitemap.xml"])
                    query = "" if locale == "en" else "?lang=fr"
                    self.assertIn(f'href="/contact.html{query}#enquiry"', html)
                    for item in snippets[key]:
                        self.assertIn(item, html)
                    self.assertNotRegex(html, r"\b[0-2]?\d:\d{2}\b|€|\b\d+ minutes\b")
        regional = self.families["riviera-ter-day-trips"]["records"]
        self.assertEqual([record["destination"] for record in regional],
                         ["Cannes", "Nice-Ville", "Monaco–Monte-Carlo", "Menton"])

    def test_release_is_identical_to_exported_live_pages(self):
        legacy = site_manifest()
        legacy["families"] = [family for family in legacy["families"] if family["template"] == "comparison"]
        first, second = self.output / "old-default", self.output / "new-default"
        build(first, legacy, self.data)
        build(second, self.manifest, self.data)
        self.assertEqual(tree(first), tree(second))
        released = self.output / "release"
        report = build(released, self.manifest, self.data, release_requested=True)
        self.assertTrue(report["public-beach-comparison"]["emitted"])
        self.assertTrue(all(report[key]["emitted"] for key in self.families))
        for name, body in tree(released).items():
            self.assertEqual(body, (SITE / name).read_bytes(), name)
        sitemap = XML.parse(released / "sitemap.xml")
        existing = {node.text for node in XML.fromstring(baseline_content("sitemap.xml")).findall(".//{*}loc")}
        existing.update(ORIGIN + path for pair in self.manifest["travel_release"]["routes"].values()
                        for path in pair.values())
        beaches = {ORIGIN + "/guides/antibes-public-beach-facilities.html",
                   ORIGIN + "/fr/guides/plages-publiques-antibes-equipements.html"}
        new_routes = set()
        for family in self.families.values():
            for locale, entry in family["locales"].items():
                route = entry["route"]
                new_routes.add(route)
                html = (released / route[1:]).read_text()
                self.assertNotIn("noindex", html)
                self.assertIn(f'<link rel="canonical" href="{ORIGIN}{route}">', html)
                self.assertIn(f'<html lang="{locale}">', html)
                for lang, alternate in family["locales"].items():
                    self.assertIn(f'hreflang="{lang}" href="{ORIGIN}{alternate["route"]}"', html)
                for parent in ("index.html", "about.html"):
                    self.assertIn(f'href="{route}"', (released / parent).read_text())
        urls = [node.text for node in sitemap.findall(".//{*}loc")]
        festive = {ORIGIN + path for pair in self.manifest["festive_release"]["routes"].values()
                   for path in pair.values()}
        cannes = {ORIGIN + path for pair in self.manifest["cannes_release"]["routes"].values()
                  for path in pair.values()}
        annual = {ORIGIN + path for pair in self.manifest['annual_release']['routes'].values() for path in pair.values()}
        winter = {ORIGIN + path for pair in self.manifest["winter_release"]["routes"].values() for path in pair.values()}
        semantic = {ORIGIN + page["route"] for hub in self.manifest["semantic_navigation"]["hubs"]
                    for page in hub["locales"].values()}
        stays = {ORIGIN + page["route"] for plan in self.manifest["stay_itineraries"]["plans"]
                 for page in plan["locales"].values()}
        comparisons = {ORIGIN + page["route"] for item in self.manifest["annual_comparisons"]["comparisons"]
                       for page in item["locales"].values()}
        decisions = {ORIGIN + p["route"] for item in self.manifest["stay_decisions"]["pages"]
                     for p in item["locales"].values()}
        transport = {ORIGIN + p["route"] for p in self.manifest["transport_decisions"]["decision"]["locales"].values()}
        event_stay = {ORIGIN + p["route"] for item in self.manifest["event_stay"]["pages"] for p in item["locales"].values()}
        surfaces = {ORIGIN + p["route"] for p in self.manifest["beach_choices"]["page"]["locales"].values()}
        destinations = {ORIGIN + p["route"] for item in self.manifest["destination_choices"]["destinations"] for p in item["locales"].values()}
        season_routes = {ORIGIN + p["route"] for p in self.manifest["seasonal_stays"]["page"]["locales"].values()}
        self.assertCountEqual(urls, existing | beaches | festive | cannes | annual | winter | semantic | stays | comparisons | decisions | transport | event_stay | surfaces | destinations | season_routes |
                              {ORIGIN + route for route in new_routes})
        self.assertEqual(len(new_routes), 6)

    def test_release_requires_both_approvals_and_current_evidence(self):
        family = self.families["nice-airport-antibes-train"]
        for flag in family["approval"]:
            sample = deepcopy(self.manifest)
            candidate = next(entry for entry in sample["families"] if entry["id"] == family["id"])
            candidate["approval"][flag] = False
            report = build(self.output / flag, sample, self.data, release_requested=True)
            self.assertFalse(report[family["id"]]["emitted"])
        self.manifest["route_sources"]["nice-airport"]["reviewed_on"] = "2026-01-01"
        report = build(self.output / "stale-release", self.manifest, self.data, release_requested=True)
        self.assertFalse(report[family["id"]]["emitted"])
        self.assertTrue(report["public-beach-comparison"]["emitted"])

    def test_incomplete_or_old_route_evidence_suppresses_the_pair_without_harming_others(self):
        source = self.manifest["route_sources"]["nice-airport"]
        source["reviewed_on"] = "2026-01-01"
        target = self.output / "stale"
        report = build(target, self.manifest, self.data, preview=True)
        self.assertFalse(report["nice-airport-antibes-train"]["emitted"])
        self.assertTrue(report["riviera-ter-day-trips"]["emitted"])
        for entry in self.families["nice-airport-antibes-train"]["locales"].values():
            self.assertFalse((target / entry["route"][1:]).exists())
        source["reviewed_on"] = "2026-12-20"
        report = build(self.output / "future", self.manifest, self.data, preview=True)
        self.assertFalse(report["nice-airport-antibes-train"]["emitted"])
        data = eligible_data(AS_OF, include_beaches=False)
        report = build(self.output / "missing", self.manifest, data, preview=True)
        self.assertFalse(report["antibes-car-free"]["emitted"])
        self.assertTrue(report["riviera-ter-day-trips"]["emitted"])
        self.data["view"] = "reference"
        with self.assertRaises(ValueError):
            build(self.output / "reference", self.manifest, self.data, preview=True)

    def test_invalid_route_records_fail_closed(self):
        original = site_manifest()
        for mutation in (
            lambda f, _s: f["records"][0].update(sources=["unknown"]),
            lambda f, _s: f["records"][0].update(sources=["ter-airport"]),
            lambda f, _s: f["records"][0].update(duration=15),
            lambda f, _s: f["records"][1].update(origin="Nice-Ville"),
            lambda f, _s: f["records"][1]["locales"].pop("fr"),
            lambda f, _s: f["records"][1]["locales"]["fr"].update(planning="Le trajet dure 15 minutes."),
            lambda _f, s: s["nice-airport"].update(url="https://invalid.example/airport"),
        ):
            with self.subTest(mutation=mutation):
                bad = deepcopy(original)
                family = next(item for item in bad["families"] if item["id"] == "nice-airport-antibes-train")
                mutation(family, bad["route_sources"])
                with self.assertRaises(ValueError):
                    validate_manifest(bad)

    def test_edit_to_typed_evidence_changes_only_its_two_pages(self):
        first, replay, after = (self.output / name for name in ("first", "replay", "after"))
        build(first, self.manifest, self.data, preview=True)
        build(replay, self.manifest, self.data, preview=True)
        self.assertEqual(tree(first), tree(replay))
        family = self.families["antibes-car-free"]
        for locale in ("en", "fr"):
            family["records"][0]["locales"][locale]["planning"] += " Synthetic."
        build(after, self.manifest, self.data, preview=True)
        before, updated = tree(first), tree(after)
        self.assertEqual(before.keys(), updated.keys())
        self.assertEqual({key for key in before if before[key] != updated[key]},
                         {entry["route"].lstrip("/") for entry in family["locales"].values()})
