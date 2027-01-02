"""Existing festival dates and a weekday alternative have independent review windows."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from verify_violet_visit_export import ROUTES

class VioletVisitTests(unittest.TestCase):
    def test_scoped_date_windows(self):
        manifest=site_manifest()
        with TemporaryDirectory() as tmp:
            for day,active in [(date(2026,12,28),False),(date(2026,12,29),True),
                               (date(2027,1,5),True),(date(2027,1,12),True),(date(2027,1,13),False)]:
                output=Path(tmp)/day.isoformat()
                build(output,manifest,eligible_data(day),release_requested=True,render_pages=True)
                for route in ROUTES:
                    html=(output/route).read_text()
                    block=html.split('<section class="violet-visit-decision">',1)[1].split('</section>',1)[0]
                    self.assertTrue(all(source in block for source in (
                        'fete-des-violettes-tourrettes-sur-loup-fr-2945918','musee-la-bastide-aux-violettes-2993640')))
                    self.assertEqual('2027-01-12' in block,active)
                    marker="6–7 March 2027" if not route.startswith("fr/") else "6 et 7 mars 2027"
                    self.assertEqual(marker in block,active)
                    marker="10:00–12:30" if not route.startswith("fr/") else "10 h à 12 h 30"
                    self.assertEqual(marker in block,active)
                    self.assertIn("Bastide aux Violettes",block)
                    self.assertIn('rel="canonical"',html)
                    self.assertIn('#enquiry',html)
                for route in ("guides/nice-carnival.html","guides/menton-lemon-festival.html",
                              "guides/monte-carlo-rally.html","guides/mandelieu-mimosa-festival.html",
                              "guides/jazz-a-juan-visit.html"):
                    self.assertNotIn('class="violet-visit-decision"',(output/route).read_text())
    def test_invalid_claims_are_rejected(self):
        for kind in ("missing","other","bad-host"):
            manifest=site_manifest()
            record=manifest["winter"]["violet_visit_decision"]
            if kind=="missing":
                record["claims"][0]["source"]="imaginary"
            elif kind=="other":
                record["owner"]="monte-carlo-rally"
            else:
                record["museum_sources"]["bastide-weekdays"]["url"]="https://example.com/false"
            with TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):
                    build(Path(tmp)/"bad",manifest,eligible_data(date(2026,12,29)),release_requested=True)
if __name__=="__main__":
    unittest.main()
