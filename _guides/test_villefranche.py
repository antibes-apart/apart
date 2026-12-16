from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class VillefrancheTrip(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "villefranche-sur-mer")

    def test_platform_lift_and_beach_stairs_facts_withdraw_independently_of_the_plan(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale, platform, stairs in (
            ("en", "two lifts", "SNCF identifies stairs"),
            ("fr", "deux ascenseurs", "La SNCF indique un escalier"),
        ):
            for part in (platform, stairs):
                self.assertIn(part, fresh[locale])
                self.assertNotIn(part, stale[locale])
            self.assertIn("garesetconnexions.sncf", stale[locale])
            self.assertIn("horaires/villefranche-sur-mer/antibes", stale[locale])
