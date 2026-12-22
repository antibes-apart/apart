from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from seasonal_stays import generate


class SpringDecisionTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.c = self.manifest["seasonal_stays"]

    def test_spring_regional_choices_are_distinct_and_evergreen(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for day, live in ((date(2026, 12, 22), True), (date(2027, 1, 13), False)):
                target = root / str(day)
                owners = []
                report = build(target, self.manifest, eligible_data(day), release_requested=True,
                               render_pages=True, inventory=owners)
                for choice in self.c["seasons"]["spring"]["regional_choices"]:
                    self.assertEqual(report["seasonal_stays"]["sources"][choice["source"]]["current"], live)
                    self.assertFalse(report["seasonal_stays"]["sources"][choice["source"]]["dated_public_claim"])
                for lang, page in self.c["page"]["locales"].items():
                    html = (target / page["route"].lstrip("/")).read_text()
                    self.assertEqual(html.count('class="spring-regional-choices"'), 1)
                    self.assertIn("jardin-thuret.hub.inrae.fr", html)
                    self.assertIn("mnhn.fr/fr/jardin-botanique-val-rahmeh-menton", html)
                    self.assertIn("villa-ephrussi.com/fr/preparer-sa-visite/conditions-dacces", html)
                    self.assertIn("musee-matisse-nice.org/fr/informations-pratiques/", html)
                    self.assertNotRegex(html, r"datetime=|2027|°C|€|\b\d+\s*(?:min|km)")
                    self.assertIn("1991–2020", html)
                    for choice in self.c["seasons"]["spring"]["regional_choices"]:
                        owner = next(f for f in owners if f["id"] == choice["owner"])
                        path = owner["locales"][lang]["route"]
                        self.assertEqual(html.count(f'href="{path}"'), 1)
                        self.assertTrue((target / path.lstrip("/")).exists())
                    grasse = self.manifest["annual_release"]["routes"]["grasse-expo-rose"][lang]
                    event_html = (target / grasse.lstrip("/")).read_text()
                    self.assertEqual(event_html.count('class="annual-planning"'), 1)
                    self.assertIn(f'href="{page["route"]}#spring"', event_html)
                if live:
                    selected = [(family,{}) for family in owners if family["id"] != self.c["page"]["id"]]
            bad = deepcopy(self.c)
            bad["seasons"]["spring"]["regional_choices"].append(deepcopy(bad["seasons"]["spring"]["regional_choices"][0]))
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                generate(bad,self.manifest["travel_guides"]["climate"],selected,date(2026,12,22))
