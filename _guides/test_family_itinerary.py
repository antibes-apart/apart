"""Four-day family shape, missing dependencies and source expiry in linked family owner."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import ORIGIN,build,eligible_data,site_manifest
from stay_itineraries import select
from verify_family_itinerary_export import NEW,LINKS
from verify_travel_export import sitemap

KEY = "four-day-family-car-free-stay"
FAMILY = {"en":"guides/french-riviera-family-nature-science.html",
          "fr":"fr/guides/cote-azur-famille-nature-sciences.html"}
FRESH = {"en":"virtual dive from age 10","fr":"plongée virtuelle à partir de 10 ans"}
STALE = {"en":"Check current age requirements","fr":"Vérifiez les âges requis"}

class FamilyItineraryTests(unittest.TestCase):
    def test_protected_boundaries_and_no_unqualified_family_day(self):
        manifest=site_manifest()
        bad=deepcopy(manifest["stay_itineraries"])
        p=next(x for x in bad["plans"] if x["id"]==KEY)
        p["sequence"][2]["guide"]="grasse"
        with self.assertRaisesRegex(ValueError,"age-aware outing"):
            select(bad,[])
        good=manifest["stay_itineraries"]
        self.assertNotIn(KEY,[f["id"] for f,_ in select(good,[])])

    def test_exact_bilingual_owners_source_fallback_and_protected_tools(self):
        m=site_manifest()
        with TemporaryDirectory() as work:
            for day,active in [(date(2026,12,24),True),(date(2027,1,13),False)]:
                out=Path(work)/day.isoformat()
                build(out,m,eligible_data(day),release_requested=True,render_pages=True)
                for route in NEW:
                    locale="fr" if route.startswith("fr/") else "en"
                    body=(out/route).read_text()
                    self.assertEqual(body.count('class="stay-day"'),4)
                    self.assertIn(f'rel="canonical" href="{ORIGIN}/{route}"',body)
                    for alt in NEW:
                        lang="fr" if alt.startswith("fr/") else "en"
                        self.assertIn(f'hreflang="{lang}" href="{ORIGIN}/{alt}"',body)
                    self.assertIn(ORIGIN+"/"+route,sitemap((out/"sitemap.xml").read_bytes()))
                    self.assertIn(f'href="/{FAMILY[locale]}"',body)
                    self.assertNotIn(FRESH[locale],body)
                    self.assertIn(FRESH[locale] if active else STALE[locale],(out/FAMILY[locale]).read_text())
                    self.assertIn("holiday-budget.html" if locale=="en" else "budget-vacances.html",body)
                    self.assertIn("itinerary.html" if locale=="en" else "itineraire.html",body)
                    self.assertIn('data-enquiry-surface="guide"',body)
                    for donor in LINKS:
                        if donor.startswith("fr/")==route.startswith("fr/"):
                            self.assertEqual(body.count(f'href="/{donor}"'),1)
                            self.assertEqual((out/donor).read_text().count(f'href="/{route}"'),1)
            for route in NEW:
                self.assertEqual((Path(work)/"2026-12-24"/route).read_bytes(),(Path(work)/"2027-01-13"/route).read_bytes())
