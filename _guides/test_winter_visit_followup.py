"""Reviewed winter visitor choices remain bilingual, bounded and on existing URLs."""
import json
from datetime import date
from pathlib import Path
import unittest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_tourism"))
import winter

ROOT = Path(__file__).resolve().parents[1]

class WinterVisitFollowup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((ROOT / '_guides/winter.json').read_text())
        cls.approval = json.loads((ROOT / '_guides/winter-release.json').read_text())

    def test_scoped_fresh_and_expired(self):
        for day, active in ((date(2027, 1, 2), True), (date(2027, 1, 17), False)):
            selected, _ = winter.approved(self.raw, self.approval, day)
            by_id = {f['id']: pages for f, pages in selected}
            for lang in ('en', 'fr'):
                self.assertEqual('winter-stay-choices' in by_id['nice-carnival'][lang], active)
                for key in ('menton-lemon-festival', 'mandelieu-mimosa-festival'):
                    self.assertEqual(self.approval['festival_visit_decisions'][key]['claims'][0]['text'][lang] in by_id[key][lang], active)
            self.assertEqual(len(selected), 5)

    def test_pages_source_guards_and_existing_routes(self):
        selected, _ = winter.approved(self.raw, self.approval, date(2027, 1, 2), pages_source=True)
        for family, pages in selected:
            if family['id'] not in ('nice-carnival', 'menton-lemon-festival', 'mandelieu-mimosa-festival'):
                continue
            for lang in ('en', 'fr'):
                self.assertIn('winter_day >= 20270102 and winter_day <= 20270116', pages[lang])
                self.assertTrue((ROOT / family['locales'][lang]['route'].lstrip('/')).exists())

    def test_official_links_and_no_new_routes(self):
        decisions = self.approval['festival_visit_decisions']
        self.assertIn('www.fete-du-citron.com', decisions['menton-lemon-festival']['sources']['menton-corso']['url'])
        self.assertIn('www.mandelieu-tourisme.com', decisions['mandelieu-mimosa-festival']['sources']['mandelieu-programme']['url'])
        for family, pages in winter.approved(self.raw, self.approval, date(2027, 1, 2))[0]:
            for lang in ('en', 'fr'):
                self.assertTrue((ROOT / family['locales'][lang]['route'].lstrip('/')).is_file())

    def test_winter_stay_and_school_calendar_are_scoped(self):
        for day, active in ((date(2027, 1, 2), True), (date(2027, 1, 17), False)):
            selected, _ = winter.approved(self.raw, self.approval, day)
            pages = next(p for f, p in selected if f['id'] == 'nice-carnival')
            for lang in ('en', 'fr'):
                self.assertEqual('www.education.gouv.fr' in pages[lang], True)
                self.assertEqual('MIDEM lists 19–21' in pages[lang] if lang == 'en' else 'MIDEM annonce les 19–21' in pages[lang], active)
                self.assertEqual('2027' in pages[lang] and 'zone B' in pages[lang] if lang == 'fr' else 'school zone B' in pages[lang], active)

    def test_unknown_owner_rejected(self):
        from copy import deepcopy
        bad = deepcopy(self.approval)
        bad['festival_visit_decisions']['unexpected'] = bad['festival_visit_decisions']['menton-lemon-festival']
        with self.assertRaises((ValueError, AssertionError)):
            winter.approved(self.raw, bad, date(2027, 1, 2))

if __name__ == '__main__':
    unittest.main()
