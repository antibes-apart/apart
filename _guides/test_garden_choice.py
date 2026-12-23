"""Regional garden decisions, exact bilingual routes and source expiry."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import ORIGIN, build, eligible_data, parse_date, site_manifest
from verify_garden_choice_export import NEW, LINKS

MARKERS = (
    ("40 themed plant zones", "40 espaces végétaux"),
    ("78 Corniche Fleurie", "78 corniche Fleurie"),
    ("31 March 2027", "31 mars 2027"),
    ("nine themed ornamental gardens", "neuf jardins d’ornement thématiques"),
    ("bus 15", "bus 15"),
)

class GardenChoiceTests(unittest.TestCase):
    def test_exact_owners_and_safe_source_windows(self):
        manifest = site_manifest()
        with TemporaryDirectory() as work:
            for day, live, closure in (
                ("2026-12-22", False, False),
                ("2026-12-23", True, True),
                ("2026-12-25", True, True),
                ("2026-12-26", True, False),
                ("2027-01-12", True, False),
                ("2027-01-13", False, False),
            ):
                out = Path(work)/day
                report = build(out, manifest, eligible_data(parse_date(day)), release_requested=True, render_pages=True)
                self.assertEqual(report["riviera-garden-day-trips"]["current_claims"], 6*live + 2*closure)
                for path in NEW:
                    fr = path.startswith("fr/")
                    locale = "fr" if fr else "en"
                    html = (out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"', html)
                    for alt in NEW:
                        lang = "fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"', html)
                    for en, french in MARKERS:
                        self.assertEqual((french if fr else en) in html, live)
                    self.assertEqual(("25 décembre 2026" if fr else "25 December 2026") in html, closure)
                    for section in manifest["travel_guides"]["guides"]["riviera-garden-day-trips"]["sections"]:
                        for claim in section["claims"]:
                            url = manifest["travel_guides"]["sources"][claim["source"]]["url"]
                            fresh = closure if "through" in claim else live
                            self.assertIn(url, html)
                            self.assertIn(claim["text" if fresh else "fallback"][locale], html)
                    self.assertIn(f'href="/{path}"', (out/"about.html").read_text())
                    self.assertIn("/contact.html", html)
                    for peer in LINKS:
                        if peer.startswith("fr/") == fr:
                            self.assertEqual(html.count(f'href="/{peer}"'), 1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'), 1)

if __name__ == "__main__":
    unittest.main()
