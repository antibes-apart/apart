from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class MauriceRouvier(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "maurice-rouvier-promenade")

    def test_exact_direction_segment_distance_and_inland_option_expire(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale, distance in (("en", "1.3 km"), ("fr", "1,3 km")):
            for part in (distance, "Lycée Masséna", "Place Marinoni" if locale == "en" else "place Marinoni"):
                self.assertIn(part, fresh[locale])
                self.assertNotIn(part, stale[locale])
            self.assertIn("autourdemoi.lignesdazur.com", stale[locale])
            self.assertIn("saintjeancapferrat-tourisme.fr", stale[locale])
