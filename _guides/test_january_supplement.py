from datetime import date
import unittest

from build import site_manifest
from travel_guides import select


class JanuarySupplement(unittest.TestCase):
    def render(self, iso, pages_source=False):
        manifest = site_manifest()
        rows, _ = select(manifest["travel_guides"], manifest["travel_release"],
                         date.fromisoformat(iso), pages_source=pages_source)
        return next(copy for family, copy in rows if family["id"] == "antibes-month-1")

    def test_notice_and_link_withdraw_together_after_january_first(self):
        for day in ("2026-12-16", "2027-01-01"):
            for text in self.render(day).values():
                self.assertIn("Gallice", text)
                self.assertIn("infos-pratiques-feu-dartifice-du-1er-janvier", text)
        for day in ("2026-12-15", "2027-01-02", "2027-01-13"):
            for text in self.render(day).values():
                self.assertNotIn("Gallice", text)
                self.assertNotIn("infos-pratiques-feu-dartifice-du-1er-janvier", text)
                self.assertIn("picasso", text)

    def test_liquid_keeps_dated_claim_and_link_in_same_window(self):
        for text in self.render("2026-12-16", True).values():
            match = text.split("{% if travel_day >= 20261216 and travel_day <= 20270101 %}", 1)[1]
            fresh, stale = match.split("{% else %}", 1)
            self.assertIn("Gallice", fresh)
            self.assertIn("infos-pratiques-feu-dartifice-du-1er-janvier", fresh)
            self.assertTrue(stale.startswith("{% endif %}"))
