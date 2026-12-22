from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from stay_comparisons import validate_comparison
from verify_regional_base_export import PATHS


class RegionalBaseTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()

    def test_scenario_evidence_and_expiry(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for day, live in ((date(2026, 12, 22), True), (date(2027, 1, 13), False)):
                out = root / str(day)
                build(out, self.manifest, eligible_data(day), release_requested=True, render_pages=True)
                for path in PATHS:
                    html = (out / path).read_text()
                    lang = "fr" if path.startswith("fr/") else "en"
                    self.assertIn('class="stay-comparison"', html)
                    self.assertEqual(html.count('<table class="travel-choices"'), 1)
                    self.assertEqual(html.count('<th scope="row">'), 3)
                    self.assertIn("zou-cote-d-azur", html)
                    self.assertIn("published by the owner" if lang == "en" else "publié par le propriétaire", html)
                    self.assertIn('rel="canonical"', html)
                    self.assertIn('hreflang="en"', html)
                    self.assertIn('hreflang="fr"', html)
                    self.assertNotRegex(html, r"€|\b\d+\s*(?:min|km)")
                    self.assertEqual(("Source review valid through" if lang == "en" else "Source vérifiée jusqu’au") in html, live)
                    if "cannes" in path:
                        self.assertIn("horaires/cannes/antibes", html)
                        self.assertIn("/vieux-port.html", html)
                        self.assertEqual(("correct boarding point" if lang == "en" else "bon embarcadère") in html, live)
                    else:
                        self.assertIn("horaires/nice/menton", html)
                        self.assertEqual(("a different station" if lang == "en" else "une autre gare") in html, live)

    def test_regional_axis_requires_a_table_and_multiple_sources(self):
        guide = deepcopy(self.manifest["travel_guides"]["guides"]["antibes-vs-nice"])
        guide["sections"][-1].pop("columns")
        with self.assertRaisesRegex(ValueError, "scenario"):
            validate_comparison(guide)
        guide = deepcopy(self.manifest["travel_guides"]["guides"]["antibes-vs-cannes"])
        for claim in guide["sections"][-1]["claims"]:
            claim["source"] = "regional-coast-rail-map"
        with self.assertRaisesRegex(ValueError, "distinct evidence"):
            validate_comparison(guide)
