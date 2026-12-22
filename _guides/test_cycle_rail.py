"""Official mixed route and operator bicycle-carriage restrictions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_cycle_rail_export import NEW,LINKS

class CycleRailTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2027-01-12",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-coastal-cycle-rail"]["current_claims"],7 if live else 0)
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    for en,fr in (("Col d’Èze","col d’Èze"),("cargo bicycles","vélos cargos"),
                                  ("provisional sections","tronçons provisoires"),("substitute road coaches","autocars réguliers ou de substitution")):
                        self.assertEqual((fr if path.startswith("fr/") else en) in html,live)
                    for url in ("lamediterraneeavelo.com/itineraire/cannes-nice",
                                "lamediterraneeavelo.com/itineraire/nice-menton",
                                "voyager-avec-velo/a-bord","voyager-avec-velo/reservation-velo"):
                        self.assertIn(url,html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
