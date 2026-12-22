"""Official mixed route and operator bicycle-carriage restrictions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_saint_tropez_export import NEW,LINKS

class SaintTropezTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2027-01-12",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["saint-tropez-without-car"]["current_claims"],7 if live else 0)
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    for en,fr in (("2027 season from May into October","saison 2027 de mai à octobre"),("26 October 2026 through 30 April 2027","26 octobre 2026 au 30 avril 2027"),("closed to the public since 19 October 2026","fermé au public depuis le 19 octobre 2026"),("arrives at Saint-Raphaël Valescure","arrive à Saint-Raphaël Valescure")):
                        self.assertEqual((fr if path.startswith("fr/") else en) in html,live)
                    for url in ("croisieres-cannes-saint-tropez","fiches-horaires-des-bus-zou/var",
                                "le-musee-de-lannonciade-se-reinvente","culture/citadelle"):
                        self.assertIn(url,html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
