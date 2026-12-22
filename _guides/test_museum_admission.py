"""Admission scope and fallback without changing cultural itinerary or inquiry."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from museum_admission import inject

PAIR={
 "five-day-cultural-stay":{"en":"/guides/five-day-cultural-antibes-itinerary.html","fr":"/fr/guides/itineraire-culturel-5-jours-antibes.html"},
 "picasso-museum-antibes":{"en":"/guides/picasso-museum-antibes.html","fr":"/fr/guides/picasso-museum-antibes.html"},
 "nice-cimiez-museums":{"en":"/guides/day-trip-nice-cimiez-museums-from-antibes.html","fr":"/fr/guides/excursion-musees-cimiez-nice-depuis-antibes.html"},
}
class MuseumAdmissionTests(unittest.TestCase):
    def test_scoped_evidence_and_existing_stays(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-22",True),("2026-12-21",False),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,manifest,eligible_data(parse_date(day)),release_requested=True,render_pages=True)
                self.assertEqual(set(report["museum_admission"]),set(PAIR))
                for owner,pair in PAIR.items():
                    self.assertEqual(report["museum_admission"][owner]["current_claims"],
                                     (3 if owner=="five-day-cultural-stay" else 2) if live else 0)
                    for lang,route in pair.items():
                        html=(out/route[1:]).read_text()
                        self.assertIn(f'rel="canonical" href="{ORIGIN}{route}"',html)
                        for alt,path in pair.items():
                            self.assertIn(f'hreflang="{alt}" href="{ORIGIN}{path}"',html)
                        self.assertIn("/contact.html",html)
                        if owner!="picasso-museum-antibes":
                            self.assertIn("museephotographie.nice.fr/tarifs/",html)
                            self.assertIn("musees-nationaux-alpesmaritimes.fr/chagall/informations-pratiques",html)
                            self.assertEqual("72 hours" in html or "72 heures" in html,live)
                            self.assertEqual("30 days" in html or "30-day" in html or "30 jours" in html,live)
                        if owner!="nice-cimiez-museums":
                            self.assertEqual("seven consecutive days" in html or "sept jours consécutifs" in html,live)
                        if owner=="five-day-cultural-stay":
                            self.assertEqual(html.count('class="stay-day"'),5)
                            self.assertIn("/tools/holiday-budget.html" if lang=="en" else "/fr/outils/budget-vacances.html",html)

    def test_protected_or_unknown_owner_rejected(self):
        manifest=site_manifest()["museum_admission"]
        self.assertEqual(inject(manifest, [], date(2026,12,22),pages_source=False),({},{}))
        manifest["modules"][0]["owner"]="budget-planner"
        with self.assertRaisesRegex(ValueError,"only three existing owners"):
            inject(manifest, [], date(2026,12,22),pages_source=False)
