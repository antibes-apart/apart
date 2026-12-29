"""Exact municipal order scope, separate event duration and source review."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, site_manifest
import json
from html import unescape

CONFIG = json.loads("{\"paths\":[\"guides/antibes-public-beach-facilities.html\",\"fr/guides/plages-publiques-antibes-equipements.html\"],\"markers\":[\"from notification through 16 April 2027 inclusive\",\"dès notification et jusqu’au 16 avril 2027 inclus\"],\"safe\":[\"The notification date is not shown in the published document\",\"La date de notification ne figure pas sur le document publié\"],\"fallback\":[\"An expired source review is not evidence that access has reopened\",\"Une vérification de source arrivée à échéance ne confirme pas la réouverture\"],\"ids\":[\"3535/26\",\"3536/26\",\"3537/26\"]}")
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
