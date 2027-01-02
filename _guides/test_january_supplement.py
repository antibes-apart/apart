from datetime import date
import unittest

from build import site_manifest
from travel_guides import select

KEY = "new-year-2027-juan-access"
URL = "infos-pratiques-feu-dartifice-du-1er-janvier"


class JanuarySupplement(unittest.TestCase):
    def test_expired_notice_and_source_are_retired(self):
        manifest = site_manifest()
        self.assertNotIn(KEY, manifest["travel_guides"]["sources"])
        for day in ("2026-12-16", "2027-01-01", "2027-01-02", "2027-01-13"):
            for pages_source in (False, True):
                rows, _ = select(manifest["travel_guides"], manifest["travel_release"],
                                 date.fromisoformat(day), pages_source=pages_source)
                copies = next(copy for family, copy in rows if family["id"] == "antibes-month-1")
                for text in copies.values():
                    self.assertNotIn("Gallice", text)
                    self.assertNotIn(URL, text)
                    self.assertIn("picasso", text.lower())


if __name__ == "__main__":
    unittest.main()
