"""Independent return and central Nice walk/park choices."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from verify_nice_centre_export import NEW,LINKS

class NiceCentreTests(unittest.TestCase):
    def test_scoped_evidence_and_links(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2027-01-12",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["nice-old-town-castle-hill"]["current_claims"],8 if live else 0)
                for path in NEW:
                    html=(out/path).read_text()
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',html)
                    self.assertEqual("rue des Ponchettes" in html,live)
                    self.assertEqual("Quai Rauba Capeu" in html or "quai Rauba Capeu" in html,live)
                    self.assertIn("sncf-connect.com/train/horaires/antibes/nice",html)
                    self.assertIn("sncf-connect.com/train/horaires/nice/antibes",html)
                    self.assertIn('href="/'+path+'"',(out/"about.html").read_text())
                    self.assertIn("/contact.html",html)
                    for peer in LINKS:
                        if peer.startswith("fr/")==path.startswith("fr/"):
                            self.assertEqual(html.count(f'href="/{peer}"'),1)
                            self.assertEqual((out/peer).read_text().count(f'href="/{path}"'),1)
