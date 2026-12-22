"""Existing transport owner: source-reviewed alternative to airport rail."""
from datetime import date
import unittest
from source_review_queue import report
class AirportExpressTests(unittest.TestCase):
    def test_existing_owner_and_exact_source_review_boundary(self):
        expected={"airport-express-stops":2,"airport-express-regional":1,"airport-express-traffic":1}
        for day,state in [(date(2026,12,21),"future"),(date(2026,12,22),"current"),(date(2027,1,12),"current"),(date(2027,1,13),"stale")]:
            result=report(day,7)
            rows=[r for r in result["rows"] if r["source_id"] in expected]
            self.assertEqual({key:sum(r["source_id"]==key for r in rows) for key in expected},expected)
            self.assertTrue(all(r["owner"]=="riviera-transport-pass" and r["state"]==state and r["effective_expires_on"]=="2027-01-12" for r in rows))
            self.assertTrue(all(set(r["routes"])=={"en","fr"} for r in rows))
