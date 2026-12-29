"""Exact municipal order scope, separate event duration and source review."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, site_manifest
import json
from html import unescape

CONFIG = json.loads("{\"paths\":[\"guides/antibes-provencal-market.html\",\"fr/guides/marche-provencal-antibes.html\"],\"markers\":[\"From 4 January to 12 March 2027\",\"Du 4 janvier au 12 mars 2027\"],\"safe\":[\"This is not a notice that the entire market will close\",\"Cet arrêté n’annonce pas la fermeture de tout le marché\"],\"fallback\":[\"An older works notice does not establish a present market closure or reopening\",\"Un ancien arrêté ne confirme ni une fermeture actuelle ni une réouverture du marché\"],\"ids\":[\"3520/26\"],\"enTitle\":\"January–March works around the food market\",\"frTitle\":\"Travaux de janvier à mars autour du marché alimentaire\"}")
STATES = {"before":("2026-12-28",False),"current":("2026-12-29",True),"last-day":("2027-01-12",True),"stale":("2027-01-13",False)}

class MunicipalOrderTests(unittest.TestCase):
    def test_exact_owner_and_review_boundaries(self):
        manifest=site_manifest()
        with TemporaryDirectory() as tmp:
            for label,(day,active) in STATES.items():
                target=Path(tmp)/label
                build(target,manifest,eligible_data(date.fromisoformat(day)),release_requested=True,render_pages=True)
                for i,path in enumerate(CONFIG["paths"]):
                    body=unescape((target/path).read_text())
                    self.assertEqual(CONFIG["markers"][i] in body,active)
                    self.assertEqual(CONFIG["safe"][i] in body,active)
                    self.assertEqual(CONFIG["fallback"][i] in body,not active)
                    for order in CONFIG["ids"]:
                        self.assertIn(order,body)
                self.assertEqual(sum(p.read_text().count(CONFIG["markers"][0]) for p in (target/"guides").glob("*.html") if str(p.relative_to(target)) not in CONFIG["paths"]),0)
