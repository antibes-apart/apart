from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import SITE, build, eligible_data, site_manifest
from test_guides import tree

AS_OF = date(2026, 12, 15)
TARGET = {"guides/antibes-without-car.html", "fr/guides/antibes-sans-voiture.html"}
COMPARATOR = {
    "guides/antibes-public-beach-facilities.html",
    "fr/guides/plages-publiques-antibes-equipements.html",
}


class BeachStationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = site_manifest()
        self.data = eligible_data(AS_OF)

    def test_replay_and_existing_urls(self):
        candidate, replay = self.root / "candidate", self.root / "replay"
        build(candidate, self.manifest, self.data, preview=True)
        build(replay, self.manifest, self.data, preview=True)
        self.assertEqual(tree(candidate), tree(replay))
        self.manifest.pop("beach_stations")
        baseline = self.root / "baseline"
        build(baseline, self.manifest, self.data, preview=True)
        before, after = tree(baseline), tree(candidate)
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual({key for key in before if before[key] != after[key]}, TARGET | COMPARATOR)
        for path in TARGET:
            html = (candidate / path).read_text()
            section = html.split('id="beach-stations"', 1)[1].split("</section>", 1)[0]
            for name in ("PLAGE DE LA GRAVETTE", "PLAGE DU PONTEIL", "PLAGE DULYS 1", "PLAGE DULYS 2"):
                self.assertIn(name, section)
            self.assertNotIn("PLAGE DE LA GAROUPE", section)
            self.assertIn("Non renseigné" if path.startswith("fr/") else "Unreported", section)
            self.assertNotRegex(section, r"\b\d+\s*(?:min(?:utes)?|mètres|metres|km)\b|€")
            self.assertIn('content="noindex,follow"', html)
            self.assertNotIn('rel="canonical"', html)
        for path in ("tools/holiday-budget.html", "fr/outils/budget-vacances.html",
                     "tools/itinerary.html", "fr/outils/itineraire.html", "tools/holiday-tools.js"):
            self.assertEqual((candidate / path).read_bytes(), (SITE / path).read_bytes())

    def test_stale_or_missing_evidence_uses_direction_fallback(self):
        config = self.manifest["beach_stations"]
        for date_value in ("2026-01-01", "2026-12-16"):
            config["reviewed_on"] = date_value
            self.assert_fallback(date_value, release=True)
        config["reviewed_on"] = AS_OF.isoformat()
        entities = self.data["entities"]
        for key in list(entities):
            if "juan-les-pins-plage-dulys" in key:
                del entities[key]
        self.assert_fallback("missing")

    def assert_fallback(self, name, *, release=False):
        target = self.root / name
        build(target, self.manifest, self.data, preview=not release, release_requested=release)
        html = (target / "guides/antibes-without-car.html").read_text()
        self.assertIn("The station-to-beach details need review", html)
        self.assertIn("/en/city-map", html)
        self.assertIn("/tools/itinerary.html", html)
        self.assertNotIn("PLAGE DULYS", html)

    def test_only_mapped_guides_follow_a_revised_municipal_record(self):
        first, second = self.root / "before", self.root / "after"
        build(first, self.manifest, self.data, preview=True)
        key = "place:antibes-beaches:juan-les-pins-plage-dulys-2"
        facts = self.data["entities"][key]["fields"]
        facts["toilet_type"] = deepcopy(facts["shower_count"])
        facts["toilet_type"]["value"] = "chemical"
        build(second, self.manifest, self.data, preview=True)
        before, after = tree(first), tree(second)
        self.assertEqual({key for key in before if before[key] != after[key]}, TARGET | COMPARATOR)
        for name in TARGET:
            text = (second / name).read_text()
            self.assertIn("WC chimique", text)

    def test_release_changes_only_the_two_approved_guides(self):
        output, omitted = self.root / "release", self.root / "omit"
        build(output, self.manifest, self.data, release_requested=True)
        self.manifest["beach_stations"]["index_release"] = False
        build(omitted, self.manifest, self.data, release_requested=True)
        before, after = tree(omitted), tree(output)
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual({key for key in before if before[key] != after[key]}, TARGET)
        for path in TARGET:
            html = after[path].decode()
            self.assertIn('id="beach-stations"', html)
            self.assertNotIn("noindex", html)
            self.assertIn(f'<link rel="canonical" href="https://www.apartantibes.com/{path}">', html)
        for key in TARGET | COMPARATOR | {"sitemap.xml", "index.html", "about.html"}:
            self.assertEqual(after[key], (SITE / key).read_bytes())

    def test_unverified_station_source_fails_build(self):
        self.manifest["beach_stations"]["stations"][0]["source"] = "https://invalid.example/antibes"
        with self.assertRaisesRegex(ValueError, "source host"):
            build(self.root / "invalid", self.manifest, self.data, release_requested=True)
