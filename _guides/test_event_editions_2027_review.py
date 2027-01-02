"""Public edition notes require independent current sources and expire safely."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"_tourism"))
import event_stay

class EventEditionReview(unittest.TestCase):
    def test_scoped_reconciliation_preserves_history(self):
        c=json.loads((ROOT/"_guides/event-stay.json").read_text())
        self.assertEqual(event_stay.editions(c,date(2026,12,19))["series"]["status"],"conflict")
        now=event_stay.editions(c,date(2027,1,2))
        self.assertEqual(now["series"]["window"],["2027-02-12","2027-02-17"])
        self.assertEqual(now["games"]["window"],["2027-02-26","2027-02-28"])
        self.assertEqual(now["mipim"]["status"],"conflict")
        self.assertEqual(event_stay.editions(c,date(2027,1,17))["series"]["status"],"stale")

    def test_bilingual_notes_match_existing_pages_and_expire(self):
        c=json.loads((ROOT/"_guides/event-stay.json").read_text())
        ids={g for p in c["pages"] for g in p["guides"]}
        selected=[({"id":k,"locales":{l:{"route":"/"+k+".html","title":k} for l in ("en","fr")}}, {}) for k in ids]
        pages,_,_=event_stay.generate(c,selected,date(2027,1,2),pages_source=True)
        for family,groups in pages:
            self.assertTrue(family["event_review_pages_source"])
            for lang,page in family["locales"].items():
                fragment=groups[lang].split('<section class="event-stay-decision">',1)[0]
                html=(ROOT/page["route"].lstrip("/")).read_text()
                self.assertIn(fragment,html)
                self.assertIn("event_review_day <= 20270116",fragment)
        stale,_,_=event_stay.generate(c,selected,date(2027,1,17),pages_source=False)
        self.assertTrue(all('datetime="2027-' not in g["en"].split('<section class="event-stay-decision">',1)[0] for _,g in stale))

    def test_mipim_keeps_organizer_and_venue_scopes_separate(self):
        c=json.loads((ROOT/"_guides/event-stay.json").read_text())
        selected=[({"id":"mipim","locales":{"en":{"route":"/guides/mipim-cannes-from-antibes.html"},
                   "fr":{"route":"/fr/guides/mipim-cannes-depuis-antibes.html"}}},{})]
        _,details,states=event_stay.generate(c,selected,date(2027,1,2),pages_source=True)
        self.assertEqual(states["mipim"]["status"],"conflict")
        for route,html in details.items():
            if "mipim" not in route: continue
            self.assertIn('datetime="2027-03-16"',html)
            self.assertIn('datetime="2027-03-15"',html)
            self.assertIn("event_review_day <= 20270116",html)
            note=html.split('<section class="event-stay-planning">',1)[0]
            self.assertIn(note,(ROOT/route.lstrip("/")).read_text())
