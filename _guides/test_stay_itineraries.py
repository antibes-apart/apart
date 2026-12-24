from copy import deepcopy
import unittest

from build import site_manifest
from stay_itineraries import select


class StayItineraries(unittest.TestCase):
    def setUp(self):
        manifest = site_manifest()
        self.plan = manifest["stay_itineraries"]
        self.guide = [(f,{}) for f in manifest["families"]]
        self.guide += [({"id":owner,"locales":g["locales"]},{}) for owner,g in manifest["travel_guides"]["guides"].items()]
        self.guide += [({"id":g["id"],"locales":g["locales"]},{}) for g in manifest["semantic_navigation"]["hubs"]]

    def test_exact_days_and_current_localized_tool_paths(self):
        pairs = select(self.plan,self.guide)
        self.assertEqual(len(pairs),3)
        for days, (_, copies) in zip((3,5,4),pairs):
            for locale, body in copies.items():
                self.assertEqual(body.count('class="stay-day"'),days)
                self.assertIn('href="/fr/outils/budget-vacances.html"' if locale=="fr" else 'href="/tools/holiday-budget.html"',body)
                self.assertNotIn('href="/guides/' if locale=="fr" else 'href="/fr/guides/',body)

    def test_missing_dependency_withdraws_both_locales(self):
        actual = select(self.plan,[(f,c) for f,c in self.guide if f["id"]!="art-design-day-trips"])
        self.assertEqual([f["id"] for f,_ in actual],["three-day-car-free-stay", "four-day-family-car-free-stay"])

    def test_day_mismatch_or_padding_fails_closed(self):
        bad=deepcopy(self.plan)
        bad["plans"][0]["sequence"].pop()
        with self.assertRaisesRegex(ValueError,"day count"):
            select(bad,self.guide)
        bad=deepcopy(self.plan)
        bad["plans"][1]["sequence"][:3]=bad["plans"][0]["sequence"]
        with self.assertRaisesRegex(ValueError,"padded"):
            select(bad,self.guide)
