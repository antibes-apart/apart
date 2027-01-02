"""Existing winter owners use bounded 2027 reviews, not new competing routes."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "_tourism"))
import winter

class WinterReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((ROOT / "_guides/winter.json").read_text())
        cls.approval = json.loads((ROOT / "_guides/winter-release.json").read_text())

    def test_scoped_windows_and_existing_routes(self):
        for day in (date(2027, 1, 2), date(2027, 1, 17)):
            pages, status = winter.approved(self.raw, self.approval, day, pages_source=False)
            self.assertEqual(len(pages), 5)
            if day.day == 2:
                self.assertIn("2027-02-09", next(g["en"] for f, g in pages if f["id"] == "nice-carnival"))
                self.assertIn("2027-02-13", next(g["en"] for f, g in pages if f["id"] == "menton-lemon-festival"))
                self.assertIn("2027-02-10", next(g["en"] for f, g in pages if f["id"] == "mandelieu-mimosa-festival"))
            else:
                self.assertNotIn("2027-02-09", next(g["en"] for f, g in pages if f["id"] == "nice-carnival"))

    def test_nice_ticket_opening_expires_without_losing_official_link(self):
        for day, expected in ((date(2027, 1, 2), True), (date(2027, 1, 7), False)):
            pages, _ = winter.approved(self.raw, self.approval, day, pages_source=False)
            en = next(copy["en"] for family, copy in pages if family["id"] == "nice-carnival")
            self.assertEqual("6 January 2027 at 10:00" in en, expected)
            self.assertIn("https://www.nicecarnaval.com/pratique/billetterie/tarifs-et-points-de-vente/", en)

    def test_rally_renewal_is_scoped_and_expires_before_event(self):
        for day, expected in ((date(2027, 1, 2), True), (date(2027, 1, 17), False)):
            pages, _ = winter.approved(self.raw, self.approval, day, pages_source=False)
            en = next(copy["en"] for family, copy in pages if family["id"] == "monte-carlo-rally")
            self.assertEqual('<time datetime="2027-01-21">' in en, expected)
        self.assertEqual(set(self.approval["renewals"]["monte-carlo-rally"]),
                         {"rally", "rally-course", "monaco-station", "monaco-return-rail"})

    def test_generated_bilingual_fragments_match_existing_pages(self):
        pages, _ = winter.approved(self.raw, self.approval, date(2027, 1, 2), pages_source=True)
        for family, groups in pages:
            if family["id"] not in {"nice-carnival", "menton-lemon-festival", "mandelieu-mimosa-festival"}:
                continue
            for lang, page in family["locales"].items():
                html = (ROOT / page["route"].lstrip("/")).read_text()
                self.assertIn(groups[lang], html)
                self.assertIn('rel="canonical" href="https://www.apartantibes.com' + page["route"], html)

if __name__ == "__main__":
    unittest.main()

