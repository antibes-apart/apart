"""Regional family choices: activity age scope, weather closures and aquarium renovation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_family_science_export import NEW,LINKS,MONACO

class FamilyScienceTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2027-01-12",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["riviera-family-nature-science"]["current_claims"],10 if live else 0)
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    for en,fr in (("from age 10","à partir de 10 ans"),("from age 6","à partir de 6 ans"),
                                  ("orange weather alerts","vigilance orange"),("renovation of its Mediterranean Aquarium","rénovation de son aquarium Méditerranée")):
                        self.assertEqual((fr if path.startswith("fr/") else en) in html,live)
                    self.assertIn("www.parc-phoenix.org/le-parc/infos-pratiques/",html)
                    self.assertIn("musee.oceano.org/en/practical-info/",html)
                    self.assertIn("sncf-connect.com/train/horaires/monaco/antibes",html)
                    old=(out/MONACO["fr" if path.startswith("fr/") else "en"]).read_text()
                    self.assertEqual(("renovation of the Mediterranean Aquarium" in old or "rénovation de l’aquarium Méditerranée" in old),live)

                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
