"""Airport rail notice stays within the reviewed window and existing owner."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, site_manifest

ROUTES = ("guides/nice-airport-to-antibes-by-train.html", "fr/guides/aeroport-nice-antibes-en-train.html")


class RailDisruptionTests(unittest.TestCase):
    def test_inclusive_window_and_fallback(self):
        manifest = site_manifest()
        with TemporaryDirectory() as tmp:
            for day, live in ((date(2026, 12, 29), False), (date(2026, 12, 30), True),
                              (date(2027, 1, 24), True), (date(2027, 1, 25), False)):
                target = Path(tmp) / day.isoformat()
                build(target, manifest, eligible_data(day), release_requested=True, render_pages=True)
                for route in ROUTES:
                    body = (target / route).read_text()
                    self.assertEqual(("21–24 January 2027" if not route.startswith("fr/")
                                      else "21 au 24 janvier 2027") in body, live)
                    self.assertIn("les-arcs-vintimille-nice-tende-janvier", body)
                    self.assertIn('rel="canonical"', body)
                    self.assertIn("#enquiry", body)
