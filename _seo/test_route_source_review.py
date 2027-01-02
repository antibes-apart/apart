"""Actual candidate inventory: narrow dated source reviews, no paid calls."""
from datetime import date
import json
from pathlib import Path
import unittest
from evidence import inventory

ROOT=Path(__file__).resolve().parents[1]
GUIDES=ROOT/'_guides'
BASE='https://www.apartantibes.com'
PAIR=(
    '/guides/nice-airport-to-antibes-by-train.html',
    '/fr/guides/aeroport-nice-antibes-en-train.html',
    '/guides/french-riviera-without-car-ter.html',
    '/fr/guides/cote-azur-sans-voiture-ter.html',
)
class ReviewLegacyRouteSources(unittest.TestCase):
    def test_exact_record_revalidation_without_extending_other_source_windows(self):
        review=json.loads((GUIDES/'route-source-reviews.json').read_text())['sources']
        legacy=json.loads((GUIDES/'car-free.json').read_text())['sources']
        self.assertEqual(set(review), {'antibes-station','nice-tourism','nice-ville','menton-tourism','cannes-palais'})
        for key,row in review.items():
            self.assertEqual(row['url'],legacy[key]['url'])
            self.assertEqual(legacy[key]['reviewed_on'],'2026-12-14')
            self.assertEqual((row['reviewed_on'],row['expires_on']),('2026-12-25','2027-01-12'))
            self.assertTrue(row['reviewed_fact'])
        before=inventory(date(2026,12,24))
        current=inventory(date(2026,12,25))
        updated=inventory(date(2026,12,30))
        last=inventory(date(2027,1,12))
        stale=inventory(date(2027,1,13))
        self.assertEqual(set(before),set(current))
        self.assertEqual(len(current),199)
        for route in PAIR:
            self.assertFalse(before[BASE+route]['current'],route)
            applicable=updated if 'airport-to-antibes' in route or 'aeroport-nice-antibes' in route else current
            self.assertTrue(applicable[BASE+route]['current'],route)
            self.assertFalse(stale[BASE+route]['current'],route)
        for key,row in review.items():
            link=row['url']; scope=[p for p in current.values() if link in p['sources']]
            self.assertTrue(scope,key)
            def dated_record(page):
                return next(s for s in page['sources'][link] if s['source']=='route-source-reviews.json')
            for path,page in current.items():
                if link not in page['sources']:continue
                self.assertFalse(dated_record(before[path])['current'])
                self.assertTrue(dated_record(page)['current'])
                self.assertTrue(dated_record(last[path])['current'])
                self.assertFalse(dated_record(stale[path])['current'])
