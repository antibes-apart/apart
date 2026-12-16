from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class MonacoYachtShow(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "monaco-yacht-show")

    def test_guest_vs_public_days_boarding_and_stale_dates(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale, edition, restricted, boarding in (
            ("en", "22–25 September", "Wednesday 22 is by invitation", "appointment at the exhibitor"),
            ("fr", "du 22 au 25 septembre", "mercredi 22 se fait sur invitation", "avec l’accord de l’exposant"),
        ):
            for part in (edition, restricted, boarding):
                self.assertIn(part, fresh[locale])
                self.assertNotIn(part, stale[locale])
            self.assertIn("monacoyachtshow.com", stale[locale])
