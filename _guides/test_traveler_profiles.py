from copy import deepcopy
from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class TravelerProfiles(unittest.TestCase):
    def setUp(self):
        manifest = site_manifest()
        self.raw = manifest["travel_guides"]
        self.scope = manifest["travel_release"]

    def render(self, key, day):
        rows, _ = select(self.raw, self.scope, date.fromisoformat(day), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == key)

    def test_age_toilets_and_admission_are_rechecked_and_withdrawn(self):
        cases = (
            ("antibes-with-toddlers", "age two", "partir de deux ans", "changing table"),
            ("free-things-to-do-antibes", "free admission for individual visits",
             "entrée libre pour les visites individuelles", "Do not include an interior visit"),
        )
        for key, en, fr, qualification in cases:
            fresh = self.render(key, "2026-12-16")
            stale = self.render(key, "2027-01-13")
            for locale, fragment in (("en", en), ("fr", fr)):
                self.assertIn(fragment, fresh[locale])
                self.assertNotIn(fragment, stale[locale])
                self.assertIn('class="travel-profile"', stale[locale])
            self.assertIn(qualification, fresh["en"])

    def test_two_distinct_evidence_sources_required(self):
        profile = deepcopy(self.raw["guides"]["antibes-with-toddlers"]["profile"])
        profile["evidence"][1] = profile["evidence"][0]
        self.raw["guides"]["antibes-with-toddlers"]["profile"] = profile
        with self.assertRaisesRegex(ValueError, "distinct evidence"):
            self.render("antibes-with-toddlers", "2026-12-16")
