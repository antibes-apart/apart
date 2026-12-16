from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class VallaurisCeramics(unittest.TestCase):
    def render(self, iso):
        m = site_manifest()
        rows, _ = select(m["travel_guides"], m["travel_release"], date.fromisoformat(iso), pages_source=False)
        return next(copy for family, copy in rows if family["id"] == "vallauris")

    def test_collection_choice_and_transfer_details_expire(self):
        fresh = self.render("2026-12-16")
        stale = self.render("2027-01-13")
        for locale, closed, boarding in (
            ("en", "closed on Tuesdays", "Square Nabonnand"),
            ("fr", "fermeture le mardi", "square Nabonnand"),
        ):
            for part in (closed, boarding, "Massier"):
                self.assertIn(part, fresh[locale])
                self.assertNotIn(part, stale[locale])
            self.assertIn("vallauris-golfe-juan.fr", stale[locale])
            self.assertIn("musees-nationaux-alpesmaritimes.fr", stale[locale])
