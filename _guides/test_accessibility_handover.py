"""Transport assistance evidence and fallback; existing owner scope."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from accessibility_handover import inject

PAIR={
 "nice-airport-antibes-train":{"en":"/guides/nice-airport-to-antibes-by-train.html","fr":"/fr/guides/aeroport-nice-antibes-en-train.html"},
 "riviera-ter-day-trips":{"en":"/guides/french-riviera-without-car-ter.html","fr":"/fr/guides/cote-azur-sans-voiture-ter.html"},
 "antibes-car-free":{"en":"/guides/antibes-without-car.html","fr":"/fr/guides/antibes-sans-voiture.html"},
}
MARKERS={
 "nice-airport-antibes-train": (("48 hours","48 heures"),("Maurice Slama","Maurice Slama")),
 "riviera-ter-day-trips": (("24 hours","24 heures"),("30 minutes","30 minutes")),
 "antibes-car-free": (("lift operation and assistance","fonctionnement actuel des ascenseurs"),("does not establish accessibility","ne confirme pas celle")),
}
LINKS={
 "nice-airport-antibes-train":("nice.aeroport.fr/guide/passagers-mobilite-reduite","nice-saint-augustin/intermodalites"),
 "riviera-ter-day-trips":("assistance-et-accessibilite/service-assistance-gare",),
 "antibes-car-free":("antibes/accessibilite","juan-pins/infos-pratiques"),
}
class AccessibilityHandoverTests(unittest.TestCase):
    def test_scoped_evidence_and_existing_stays(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(set(report["accessibility_handover"]),set(PAIR))
                for owner,pair in PAIR.items():
                    self.assertEqual(report["accessibility_handover"][owner]["current_claims"],
                                     (3 if owner=="nice-airport-antibes-train" else 2) if live else 0)
                    for lang,route in pair.items():
                        html=(out/route[1:]).read_text()
                        self.assertIn(f'rel="canonical" href="{ORIGIN}{route}"',html)
                        for alt,path in pair.items():
                            self.assertIn(f'hreflang="{alt}" href="{ORIGIN}{path}"',html)
                        self.assertIn("/contact.html",html)
                        for markers in MARKERS[owner]:
                            self.assertEqual(markers[0 if lang=="en" else 1] in html, live)
                        for link in LINKS[owner]:
                            self.assertIn(link, html)

    def test_airport_fare_and_walking_choice_has_its_own_date_window(self):
        manifest=site_manifest()
        pair=PAIR["nice-airport-antibes-train"]
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-24",False),("2026-12-25",True),("2027-01-12",True),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(report["accessibility_handover"]["nice-airport-antibes-train"]["current_claims"],
                                 (4 if live else 3) if day!="2027-01-13" else 0)
                for lang,route in pair.items():
                    html=(out/route[1:]).read_text()
                    self.assertEqual("A0" in html,live)
                    self.assertEqual(("free tram segment" if lang=="en" else "tronçon gratuit") in html,live)
                    self.assertIn("/acces/trains",html)
                    if not live:
                        self.assertIn("tram fare boundaries" if lang=="en" else "limites tarifaires",html)

    def test_protected_or_unknown_owner_rejected(self):
        manifest=site_manifest()["accessibility_handover"]
        self.assertEqual(inject(manifest, [], date(2026,12,22),pages_source=False),({},{}))
        manifest["modules"][0]["owner"]="budget-planner"
        with self.assertRaisesRegex(ValueError,"only three existing owners"):
            inject(manifest, [], date(2026,12,22),pages_source=False)
