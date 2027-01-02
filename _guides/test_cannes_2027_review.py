"""Regression for the scoped 2027 film review; other event reviews stay independent."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "_tourism"))
import cannes_events

class FilmReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((ROOT / "_guides/cannes-events.json").read_text())
        cls.approval = json.loads((ROOT / "_guides/cannes-release.json").read_text())

    def test_scoped_review_and_expiry(self):
        _, status = cannes_events.select(self.raw, date(2027, 1, 2), approval=self.approval)
        self.assertEqual(status["film"]["edition_state"], "confirmed")
        self.assertEqual(status["mipim"]["edition_state"], "stale")
        _, expired = cannes_events.select(self.raw, date(2027, 1, 17), approval=self.approval)
        self.assertEqual(expired["film"]["edition_state"], "stale")

    def test_film_access_uses_official_category_guidance(self):
        selected, _ = cannes_events.select(self.raw, date(2027, 1, 2), approval=self.approval)
        _, groups = next((f, g) for f, g in selected if f["id"] == "film")
        for lang in ("en", "fr"):
            self.assertIn("admission-to-screenings/", groups[lang])
            self.assertIn("www.marchedufilm.com/registration/", groups[lang])
        self.assertIn("separate options", groups["en"])
        self.assertIn("options distinctes", groups["fr"])

    def test_stay_comparison_expires_with_film_review(self):
        for day, active in ((date(2027, 1, 2), True), (date(2027, 1, 17), False)):
            selected, _ = cannes_events.select(self.raw, day, approval=self.approval)
            pages = next(p for f, p in selected if f['id'] == 'film')
            for lang in ('en', 'fr'):
                self.assertEqual('film-stay-comparison' in pages[lang], active)
                if active:
                    self.assertIn('cannes/antibes', pages[lang])
                    self.assertIn('antibes/cannes', pages[lang])

    def test_bilingual_generated_fragments_and_canonicals(self):
        selected, _ = cannes_events.select(self.raw, date(2027, 1, 2),
                                         approval=self.approval, pages_source=True)
        family, groups = next((f, g) for f, g in selected if f["id"] == "film")
        for lang, page in family["locales"].items():
            html = (ROOT / page["route"].lstrip("/")).read_text()
            self.assertIn(groups[lang], html)
            self.assertIn('rel="canonical" href="https://www.apartantibes.com' + page["route"], html)
            self.assertIn("www.marchedufilm.com", groups[lang])
            self.assertIn("2027", page["title"])
            self.assertIn("20270116", groups[lang])

if __name__ == "__main__":
    unittest.main()
