"""Existing Grasse owner: separate venues and booking modes, expiry semantics."""
from datetime import date
import unittest
from source_review_queue import report

class GrassePerfumeTests(unittest.TestCase):
    def test_existing_owner_and_exact_source_review_boundary(self):
        expected={"mip-venues":2,"mip-garden-season":1,"grasse-historical-factory":1,"grasse-perfume-workshop":1}
        for day,state in [(date(2026,12,21),"future"),(date(2026,12,22),"current"),(date(2027,1,12),"current"),(date(2027,1,13),"stale")]:
            result=report(day,7)
            rows=[r for r in result["rows"] if r["owner"]=="grasse" and r["source_id"] in expected]
            counts={key:sum(r["source_id"]==key for r in rows) for key in expected}
            self.assertEqual(counts,expected)
            self.assertTrue(all(r["state"]==state and r["effective_expires_on"]=="2027-01-12" for r in rows))
            self.assertTrue(all(r["routes"]=={"en":"/guides/day-trip-grasse-from-antibes.html","fr":"/fr/guides/excursion-grasse-depuis-antibes.html"} for r in rows))
