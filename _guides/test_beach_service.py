"""Existing comparison axes retain distinct source-backed beach service choices."""
from datetime import date
import unittest
from source_review_queue import report
class BeachServiceTests(unittest.TestCase):
    def test_existing_owner_and_exact_source_review_boundary(self):
        expected={"juan-managed-richelieu":"antibes-vs-juan-les-pins","juan-managed-lutetia":"antibes-vs-juan-les-pins","juan-summer-beach-service":"antibes-vs-juan-les-pins","cannes-public-managed-concessions":"antibes-vs-cannes","cannes-zamenhof-service":"antibes-vs-cannes","nice-beach-section-directory":"antibes-vs-nice"}
        for day,state in [(date(2026,12,21),"future"),(date(2026,12,22),"current"),(date(2027,1,12),"current"),(date(2027,1,13),"stale")]:
            result=report(day,7)
            rows=[r for r in result["rows"] if r["source_id"] in expected]
            self.assertEqual(len(rows),len(expected))
            self.assertEqual({r["source_id"]:r["owner"] for r in rows},expected)
            self.assertTrue(all(r["state"]==state and r["effective_expires_on"]=="2027-01-12" for r in rows))
            self.assertTrue(all(set(r["routes"])=={"en","fr"} for r in rows))
