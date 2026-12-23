"""Bilingual public-beach rail decisions and independent source expiry."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import ORIGIN, build, eligible_data, parse_date, site_manifest
from verify_beach_rail_export import NEW, LINKS

MARKERS = (
    ("formerly Macé", "anciennement Macé"),
    ("stairs leading to the beach", "escaliers d’accès à la plage"),
    ("Menton Garavan as the railway stop", "Menton Garavan comme arrêt ferroviaire"),
    ("small sandy beach", "petite plage de sable"),
)

class BeachRailTests(unittest.TestCase):
    def test_exact_owners_and_safe_source_windows(self):
        manifest = site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",False), ("2026-12-23",True), ("2027-01-12",True), ("2027-01-13",False)):
                out = Path(work)/day
                report = build(out, manifest, eligible_data(parse_date(day)), release_requested=True, render_pages=True)
                self.assertEqual(report["riviera-public-beaches-by-train"]["current_claims"], 7 if live else 0)
                for path in NEW:
                    fr = path.startswith("fr/")
                    html = (out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"', html)
                    for alt in NEW:
                        lang = "fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"', html)
                    for en, french in MARKERS:
                        self.assertEqual((french if fr else en) in html, live)
                    for source in manifest["travel_guides"]["guides"]["riviera-public-beaches-by-train"]["sections"]:
                        for claim in source["claims"]:
                            url = manifest["travel_guides"]["sources"][claim["source"]]["url"]
                            self.assertIn(url, html)
                            self.assertIn(claim["text" if live else "fallback"]["fr" if fr else "en"], html)
                    self.assertIn(f'href="/{path}"', (out/"about.html").read_text())
                    self.assertIn("/contact.html", html)
                    for peer in LINKS:
                        if peer.startswith("fr/") == fr:
                            self.assertEqual(html.count(f'href="/{peer}"'), 1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'), 1)

if __name__ == "__main__":
    unittest.main()
