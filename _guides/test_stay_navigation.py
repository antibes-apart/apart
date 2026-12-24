"""Test complete and partial itinerary navigation without publishing missing owners."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build,eligible_data,site_manifest
from stay_itineraries import options
from verify_stay_navigation_export import ROUTES,PATHS

KEY="four-day-family-car-free-stay"

class StayNavigationTest(unittest.TestCase):
    def setUp(self):
        self.m=site_manifest()
        self.c=self.m["stay_options"]
        self.selected=[({"id":key,"locales":{lang:{"route":"/"+path,"title":key.upper()+" "+lang} for lang,path in paths.items()}},{}) for key,paths in ROUTES.items()]
    def test_partial_selection_preserves_valid_choices(self):
        choices,_=options(self.c,[(f,c) for f,c in self.selected if f["id"]!=KEY],date(2026,12,24))
        self.assertEqual(len(choices),10)
        for markup in choices.values():
            for route in ROUTES[KEY].values():
                self.assertNotIn(route,markup)
        self.assertEqual(options(self.c,self.selected[:1],date(2026,12,24))[0],{})
        invalid=deepcopy(self.c)
        invalid["options"][0]["fit"]["fr"]=invalid["options"][0]["fit"]["en"]
        with self.assertRaisesRegex(ValueError,"translated"):
            options(invalid,self.selected,date(2026,12,24))
    def test_selected_owner_no_self_link_and_same_locale_choices(self):
        with TemporaryDirectory() as work:
            for day in (date(2026,12,24),date(2027,1,13)):
                out=Path(work)/day.isoformat()
                report=build(out,self.m,eligible_data(day),release_requested=True,render_pages=True)
                self.assertEqual(report["stay_options"]["surfaces"],12)
                for owner in self.c["surfaces"]:
                    for locale,route in ROUTES[owner].items():
                        html=(out/route).read_text()
                        block=html.split('<section class="stay-options">',1)[1].split('</section>',1)[0]
                        for opt in self.c["options"]:
                            target=opt["plan"]
                            self.assertEqual(block.count('href="/'+ROUTES[target][locale]+'"'),0 if target==owner else 1)
                            other="fr" if locale=="en" else "en"
                            self.assertNotIn('href="/'+ROUTES[target][other]+'"',block)
                        self.assertEqual(block.count('aria-current="page"'),0 if owner=="antibes-rainy-day" else 1)
                        self.assertIn("meteofrance.com/previsions-meteo-france/antibes/06600",block)
                        if owner==KEY:
                            self.assertIn("www.ter.sncf.com",block)
                            self.assertIn("www.nice.aeroport.fr",block)
                self.assertEqual(report["stay_options"]["sources"]["weather-antibes"]["current"],day.month==12)
