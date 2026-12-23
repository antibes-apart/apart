"""Private queue: source windows, renderer ownership and no renewal from expiry."""
from datetime import date
import unittest
from calendar_review_queue import classify, effective_window, observed_primary, report

class CalendarReviewQueueTests(unittest.TestCase):
    def test_inclusive_renewal_and_distinct_source_review(self):
        record={"reviewed_on":"2026-12-15","expires_on":"2026-12-22",
                "renewal":{"reviewed_on":"2026-12-23","expires_on":"2027-01-03"}}
        for day,state,attention,start,end in (
            (date(2026,12,22),"current","due_soon","2026-12-15","2026-12-22"),
            (date(2026,12,23),"current","none","2026-12-23","2027-01-03"),
            (date(2027,1,3),"current","due_soon","2026-12-23","2027-01-03"),
            (date(2027,1,4),"stale","historical_scope_ended","2026-12-23","2027-01-03"),
        ):
            actual=classify(effective_window(record,day),day,date(2027,1,3),7)
            self.assertEqual((actual["source_state"],actual["attention"],
                              actual["source_reviewed_on"],actual["source_expires_on"]),
                             (state,attention,start,end))
        approval={"reviewed_on":"2026-12-16","expires_on":"2026-12-29"}
        old={"reviewed_on":"2026-12-15","expires_on":"2026-12-29"}
        day=date(2026,12,23)
        actual=classify(effective_window(old,day,approval),day,date(2027,3,7),7)
        self.assertEqual(actual["source_reviewed_on"],"2026-12-15")
        self.assertEqual(actual["effective_review_start"],"2026-12-16")
        renewal={"reviewed_on":"2026-12-22","expires_on":"2027-01-05"}
        actual=classify(effective_window(old,day,approval,renewal),day,date(2027,2,14),7)
        self.assertEqual((actual["attention"],actual["effective_expires_on"]),("none","2027-01-05"))
        self.assertEqual(classify(None,day,None,7)["attention"],"investigate")
        self.assertEqual(classify(effective_window(old,date(2026,12,30)),date(2026,12,30),None,7,True)["attention"],"withdrawn_advisory")

    def test_hub_city_is_not_another_city_with_same_dates(self):
        part={"start":"2026-12-05","end":"2027-01-03","title":{"en":"Town programme"}}
        html='<li><h3>Antibes</h3><time datetime="2026-12-05"></time><time datetime="2027-01-03"></time></li><li><h3>Menton</h3><p>Dates need rechecking</p></li>'
        self.assertTrue(observed_primary(html,part,"en","Antibes"))
        self.assertFalse(observed_primary(html,part,"en","Menton"))

    def test_actual_release_queue_and_history(self):
        now=report(date(2026,12,23),7)
        self.assertTrue(now["render_reconciled"])
        self.assertEqual(len(now["source_fingerprints_canonical_json_sha256"]),4)
        self.assertTrue(all(len(v)==64 for v in now["source_fingerprints_canonical_json_sha256"].values()))
        self.assertEqual(now["primary_events_checked"],12)
        self.assertEqual(now["next_pending_expiry"],"2026-12-29")
        self.assertTrue(all(r["routes"] for r in now["rows"]))
        unique={(r["registry"],r["source_id"],r["source_url"]) for r in now["queue"]}
        self.assertEqual(len(unique),now["unique_source_records"])
        self.assertEqual(sum(now["attention_counts"].values()),now["unique_source_records"])
        rows={(r["registry"],r["source_id"]):r for r in now["queue"]}
        self.assertEqual(rows["festive","grasse"]["attention"],"historical_scope_ended")
        self.assertEqual(rows["winter","mimosa"]["review_due_on"],"2027-01-05")
        self.assertEqual(rows["winter","nice"]["review_due_on"],"2026-12-29")
        self.assertNotEqual(rows["winter","nice"]["review_due_on"],rows["winter","mimosa"]["review_due_on"])
        self.assertTrue(all("primary_date_markers_visible" not in r or set(r["primary_date_markers_visible"])=={"en","fr"} for r in now["rows"]))
        after=report(date(2027,1,6),7)
        for row in after["queue"]:
            if row["registry"]=="festive":
                self.assertIn(row["attention"],("historical_scope_ended","withdrawn_advisory"))
        self.assertTrue(any(row["registry"]=="winter" and row["attention"]=="review_now" for row in after["queue"]))

    def test_scope_and_invalid_lead(self):
        with self.assertRaisesRegex(ValueError,"Invalid review lead"):
            report(date(2026,12,23),91)

if __name__=="__main__":
    unittest.main()
