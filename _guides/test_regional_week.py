from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from stay_itineraries import select
from verify_regional_week_export import PATHS


class RegionalWeekTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.plan = self.manifest["stay_itineraries"]["plans"][-1]
        self.assertEqual(self.plan["duration"], 7)

    def test_replacements_cannot_pad_boundaries_or_repeat_days(self):
        for index, owner in ((0, "lerins"), (3, "lerins"), (5, "lerins"), (2, "grasse")):
            c = deepcopy(self.manifest["stay_itineraries"])
            c["plans"][-1]["sequence"][index]["swaps"] = [{
                "guide": owner, "rationale": {"en": "Choose instead", "fr": "Choisissez à la place"},
            }]
            with self.assertRaisesRegex(ValueError, "replacement"):
                select(c, [])

    def test_regional_week_keeps_seven_days_and_all_links_are_same_locale(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for day, target in ((date(2026, 12, 22), "current"), (date(2027, 1, 13), "stale")):
                out = root / target
                build(out, self.manifest, eligible_data(day), release_requested=True)
                for path in PATHS:
                    html = (out / path).read_text()
                    lang = "fr" if path.startswith("fr/") else "en"
                    self.assertEqual(html.count('class="stay-day"'), 7)
                    self.assertEqual(html.count('class="stay-swaps"'), 2)
                    self.assertEqual(html.count('class="stay-regional"'), 1)
                    self.assertIn("sillages.paysdegrasse.fr", html)
                    self.assertIn("https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/carte-reseau", html)
                    self.assertIn("https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/zou-cote-d-azur", html)
                    self.assertIn("Cannes is west of Antibes" if lang == "en" else "Cannes se trouve à l’ouest d’Antibes", html)
                    self.assertIn("network map is not a timetable" if lang == "en" else "carte du réseau ne donne pas les horaires", html)
                    self.assertIn('rel="canonical"', html)
                    for owner in ("lerins", "cannes-suquet-vieux-port", "cap-antibes-coastal-path"):
                        uri = self.manifest["travel_release"]["routes"][owner][lang]
                        self.assertIn(f'href="{uri}"', html)
                        self.assertTrue((out / uri.lstrip("/")).exists())
                    self.assertNotRegex(html, r"2027|€|\b\d+\s*(?:min|km)")
                    self.assertIn("Côte d’Azur" if lang == "fr" else "French Riviera", html)
