"""Inspect the actual release in the independent spectator review window."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from verify_rally_spectators_export import ROUTES

class RallySpectatorTests(unittest.TestCase):
    def test_scoped_date_windows(self):
        manifest=site_manifest()
        with TemporaryDirectory() as tmp:
            for day,active in [(date(2026,12,28),False),(date(2026,12,29),True),
                               (date(2027,1,5),True),(date(2027,1,12),True),(date(2027,1,13),False)]:
                output=Path(tmp)/day.isoformat()
                build(output,manifest,eligible_data(day),release_requested=True,render_pages=True)
                for route in ROUTES:
                    html=(output/route).read_text()
                    block=html.split('<section class="rally-spectator-decision">',1)[1].split('</section>',1)[0]
                    self.assertTrue(all(source in block for source in (
                        'les-cartes-spectateurs-sont-disponibles-2',
                        'espace-spectateurs/inforoute',
                        'rallye-monte-carlo-historique/evenement/presentation-de-lepreuve')))
                    self.assertEqual('2027-01-12' in block,active)
                    marker="21–24 January 2027" if not route.startswith("fr/") else "21 au 24 janvier 2027"
                    self.assertEqual(marker in block,active)
                    marker="27 January–3 February 2027" if not route.startswith("fr/") else "27 janvier au 3 février 2027"
                    self.assertEqual(marker in block,active)
                    self.assertIn('rel="canonical"',html)
                    self.assertIn('#enquiry',html)
                for route in ("guides/nice-carnival.html","guides/menton-lemon-festival.html",
                              "guides/violet-festival-tourrettes.html","guides/mandelieu-mimosa-festival.html",
                              "guides/jazz-a-juan-visit.html"):
                    self.assertNotIn('class="rally-spectator-decision"',(output/route).read_text())
    def test_invalid_claims_are_rejected(self):
        for kind in ("missing","other","expired-after-event"):
            manifest=site_manifest()
            record=manifest["winter_release"]["rally_spectator_decision"]
            if kind=="missing":
                record["claims"][0]["source"]="imaginary"
            elif kind=="other":
                record["owner"]="violet-festival-tourrettes"
            else:
                record["sources"]["wrc-maps"]["expires_on"]="2027-01-21"
            with TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):
                    build(Path(tmp)/"bad",manifest,eligible_data(date(2026,12,29)),release_requested=True)
if __name__=="__main__":
    unittest.main()
