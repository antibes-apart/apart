"""Regional boat trip decisions, exact bilingual routes and source expiry."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import ORIGIN, build, eligible_data, parse_date, site_manifest
from verify_boat_trip_export import NEW, LINKS

MARKERS = (
    ("about one hour", "d’environ une heure"),
    ("two-hour promenade", "promenade de deux heures"),
    ("2 April 2027", "2 avril 2027"),
    ("5 April to 31 October", "5 avril au 31 octobre"),
)

TICKET_MARKERS = (("Quai Lunel", "quai Lunel"), ("individual Cannes–Sainte-Marguerite", "billet individuel"))

class BoatTripChoiceTests(unittest.TestCase):
    def test_exact_owners_and_safe_source_windows(self):
        manifest = site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22", False), ("2026-12-23", True), ("2026-12-25", True), ("2027-01-12", True), ("2027-01-13", False)):
                out = Path(work)/day
                report = build(out, manifest, eligible_data(parse_date(day)), release_requested=True, render_pages=True)
                ticket_live = "2026-12-25" <= day <= "2027-01-12"
                self.assertEqual(report["riviera-boat-trip-choice"]["current_claims"], 5*live + 2*ticket_live)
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
                    for en, french in TICKET_MARKERS:
                        self.assertEqual((french if fr else en) in html, ticket_live)
                    for section in manifest["travel_guides"]["guides"]["riviera-boat-trip-choice"]["sections"]:
                        for claim in section["claims"]:
                            url = manifest["travel_guides"]["sources"][claim["source"]]["url"]
                            source = manifest["travel_guides"]["sources"][claim["source"]]
                            fresh = source["reviewed_on"] <= day <= source["expires_on"]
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
