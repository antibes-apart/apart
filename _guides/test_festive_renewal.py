"""Independent date-window renewal, scope and removal of expired alerts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import ORIGIN, build, eligible_data, parse_date, site_manifest
from verify_festive_renewal_export import ANTIBES, MONACO, HUB

class FestiveRenewalTests(unittest.TestCase):
    def test_exact_festive_scope(self):
        manifest = site_manifest()
        with TemporaryDirectory() as work:
            for day, running, ant_alert, mon_alert in (
                ("2026-12-22", True, False, False),
                ("2026-12-23", True, True, True),
                ("2026-12-31", True, True, True),
                ("2027-01-01", True, False, True),
                ("2027-01-03", True, False, True),
                ("2027-01-04", False, False, False),
            ):
                dst = Path(work)/day
                build(dst, manifest, eligible_data(parse_date(day)), release_requested=True, render_pages=True)
                for route in ANTIBES | MONACO | HUB:
                    html = (dst/route).read_text()
                    fr = route.startswith("fr/")
                    new = day >= "2026-12-23"
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{route}"', html)
                    # Dates withdrawn after Jan 3; old historical review stays truthful.
                    if route in ANTIBES | HUB:
                        self.assertEqual('datetime="2026-12-05"' in html, running)
                    if route in MONACO | HUB:
                        self.assertEqual('datetime="2026-12-04"' in html, running)
                    if new and running:
                        self.assertIn('datetime="2026-12-23"', html)
                        self.assertIn('datetime="2027-01-03"', html)
                    if route in ANTIBES:
                        self.assertEqual(("15 h 30" if fr else "15:30") in html, ant_alert)
                        self.assertEqual("le-fort-carre/preparer-votre-visite" in html, ant_alert)
                    if route in MONACO:
                        self.assertEqual(("22 h à 6 h" if fr else "22:00 to 06:00") in html, mon_alert)
                        self.assertEqual("travaux-entre-nice-vintimille" in html, mon_alert)
                    self.assertIn("/contact.html", html)
                for path in ("guides/nice-christmas-market.html", "guides/cannes-christmas-market.html"):
                    if new and running:
                        self.assertIn("Dates need to be rechecked", (dst/path).read_text())
                self.assertEqual((dst/"sitemap.xml").read_bytes(), (Path(work)/"2026-12-22"/"sitemap.xml").read_bytes())

    def test_no_overlapping_or_excessive_renewal(self):
        from festive import load
        raw = site_manifest()["festive"]
        raw["sources"]["monaco"]["renewal"]["reviewed_on"] = "2026-12-22"
        with self.assertRaisesRegex(ValueError, "Invalid source renewal"):
            load(raw)

if __name__ == "__main__":
    unittest.main()
