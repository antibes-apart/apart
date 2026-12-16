from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class MonacoEPrix(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "monaco-e-prix")

    def test_fresh_race_choices_venue_and_stale_withdrawal(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale, sat, sun, quai in (
            ("en", "Saturday 1 May", "Sunday 2 May", "Quai Antoine Ier"),
            ("fr", "samedi 1er mai", "dimanche 2 mai", "quai Antoine-Ier"),
        ):
            for part in (sat, sun, quai, "25 minute"):
                if part == "25 minute" and locale == "en":
                    part = "25-minute"
                self.assertIn(part, fresh[locale])
                self.assertNotIn(part, stale[locale])
            self.assertIn("acm.mc", stale[locale])
