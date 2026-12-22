from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from verify_family_mobility_export import PATHS


class FamilyMobilityTests(unittest.TestCase):
    def test_scoped_evidence_and_safe_expiry(self):
        manifest = site_manifest()
        with TemporaryDirectory() as tmp:
            for day, live in ((date(2026, 12, 22), True), (date(2027, 1, 13), False)):
                target = Path(tmp) / str(day)
                build(target, manifest, eligible_data(day), release_requested=True, render_pages=True)
                for path in PATHS:
                    html = (target / path).read_text()
                    lang = "fr" if path.startswith("fr/") else "en"
                    self.assertIn('class="stay-comparison"', html)
                    self.assertEqual(html.count('<table class="travel-choices"'), 1)
                    self.assertEqual(html.count('<th scope="row">'), 3)
                    self.assertIn('rel="canonical"', html)
                    self.assertIn('hreflang="en"', html)
                    self.assertIn('hreflang="fr"', html)
                    self.assertIn("published by the owner" if lang == "en" else "publié par le propriétaire", html)
                    self.assertNotRegex(html, r"€|\b\d+\s*(?:min|km)|En service \(\d")
                    if "juan-les-pins" in path:
                        self.assertIn("antibes/accessibilite", html)
                        self.assertIn("juan-pins/accessibilite", html)
                        self.assertIn("envibus.fr/le-reseau/accessibilite", html)
                        self.assertEqual(("real-time lift status" if lang == "en" else "état des ascenseurs en temps réel") in html, live)
                    else:
                        self.assertIn("monaco-monte-carlo/infos-pratiques", html)
                        self.assertIn("monaco-monte-carlo/accessibilite", html)
                        self.assertIn("cam.mc/horaires/0-4/1", html)
                        self.assertEqual(("escalators without a lift" if lang == "en" else "escalators sans ascenseur") in html, live)
                    self.assertEqual(("Source review valid through" if lang == "en" else "Source vérifiée jusqu’au") in html, live)
