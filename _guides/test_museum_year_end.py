"""Dated venue-specific 2026 year-end closure notices on existing owners."""
from datetime import date
import unittest

from build import site_manifest
from source_review_queue import report
from travel_guides import select

OWNERS=("antibes-rainy-day","picasso-museum-antibes","fort-carre-antibes")
MARKERS={
    "en":("31 December 2026 at 16:00; ticket desks close at 15:30.","closed on 1 January 2027."),
    "fr":("31 décembre 2026 à 16 h ; les caisses ferment à 15 h 30.","fermé le 1er janvier 2027."),
}
SOURCE_IDS=("municipal-museums-dec31-2026","peynet-jan1-2027","picasso-jan1-2027","fort-carre-jan1-2027")


class MuseumYearEndTests(unittest.TestCase):
    def test_scoped_withdrawal_and_independent_boundaries(self):
        manifest=site_manifest()
        raw=manifest["travel_guides"]
        actual={}
        for owner,guide in raw["guides"].items():
            for section in guide["sections"]:
                keys={c["source"] for c in section["claims"]}&set(SOURCE_IDS)
                if keys: actual[owner]=keys
        self.assertEqual(actual,{
            "antibes-rainy-day":{"municipal-museums-dec31-2026","peynet-jan1-2027"},
            "picasso-museum-antibes":{"municipal-museums-dec31-2026","picasso-jan1-2027"},
            "fort-carre-antibes":{"municipal-museums-dec31-2026","fort-carre-jan1-2027"},
        })
        for day,dec,jan in (("2026-12-28",False,False),("2026-12-29",True,True),
                            ("2026-12-31",True,True),("2027-01-01",False,True),
                            ("2027-01-02",False,False)):
            rows,_=select(raw,manifest["travel_release"],date.fromisoformat(day),pages_source=False)
            pages={f["id"]:copies for f,copies in rows}
            for owner in OWNERS:
                for lang,(a,b) in MARKERS.items():
                    page=pages[owner][lang]
                    self.assertEqual(a in page,dec,(owner,lang,day))
                    self.assertEqual(b in page,jan,(owner,lang,day))
                    self.assertEqual("fermeture-intemperies-du-fort-carre" in page,dec)

    def test_source_queue_marks_expired_not_renewable(self):
        before=report(date(2026,12,31),21)
        rows=[r for r in before["rows"] if r["source_id"] in SOURCE_IDS]
        self.assertEqual(len(rows),6)
        self.assertTrue(all(r["state"]=="current" and r["fallback_kind"]=="withdraw" for r in rows))
        jan=report(date(2027,1,1),21)
        rows=[r for r in jan["rows"] if r["source_id"] in SOURCE_IDS]
        self.assertEqual(sum(r["state"]=="current" for r in rows),3)
        after=report(date(2027,1,2),21)
        rows=[r for r in after["rows"] if r["source_id"] in SOURCE_IDS]
        self.assertTrue(all(r["attention"]=="historical_scope_ended" for r in rows))
