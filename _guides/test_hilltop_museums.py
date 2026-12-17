from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class HilltopMuseumTrips(unittest.TestCase):
    def render(self, date_iso):
        m = site_manifest()
        accepted, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(date_iso),
                             pages_source=False)
        return {family["id"]: copy for family, copy in accepted}

    def test_different_transfers_disappear_outside_review_window(self):
        for day in ("2026-12-16", "2027-01-13"):
            old = self.render(day)
            current = self.render("2026-12-17")
            last = self.render("2027-01-12")
            for key, transport, venue, source in (
                    ("mougins-museums", ("Palm Express B", "Val de Mougins"), "43 rue", "palmdeplacements.fr"),
                    ("haut-de-cagnes-grimaldi", ("Square Bourdet", "Le Château"), "Suzy Solidor", "musees.cagnes.fr")):
                for locale in ("en", "fr"):
                    for fact in (*transport, venue):
                        self.assertIn(fact, current[key][locale])
                        self.assertIn(fact, last[key][locale])
                        self.assertNotIn(fact, old[key][locale])
                    self.assertIn(source, old[key][locale])
