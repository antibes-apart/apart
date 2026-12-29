"""Offline dated-source review, exact owner/claim boundaries and expiry behavior."""
from datetime import date
import unittest

from build import site_manifest
from festive import Source
from source_review_queue import classify, report, rows_for

class SourceReviewQueueTests(unittest.TestCase):
    def test_inclusive_effective_boundaries_and_unknown(self):
        src=Source("https://www.nice.fr/example","Ville",date(2026,12,22),date(2027,1,12))
        claim={"through":"2026-12-31","fallback":{}}
        self.assertEqual(classify(src,claim,date(2026,12,21),5)["state"],"future")
        before=classify(src,claim,date(2026,12,22),5)
        self.assertEqual((before["state"],before["attention"]),("current","none"))
        last=classify(src,claim,date(2026,12,31),5)
        self.assertEqual((last["state"],last["attention"],last["days_until_expiry"]),("current","upcoming",0))
        self.assertEqual(last["source_expires_on"],"2027-01-12")
        self.assertEqual(last["effective_expires_on"],"2026-12-31")
        self.assertEqual(classify(src,claim,date(2027,1,1),5)["state"],"stale")
        self.assertEqual(classify(src,claim,date(2027,1,1),5)["attention"],"historical_scope_ended")
        unknown=classify(None,claim,date(2027,1,1),5)
        self.assertEqual((unknown["state"],unknown["attention"],unknown["effective_expires_on"]),("unknown","investigate",None))

    def test_selected_owner_scope_and_current_renderer_reconciliation(self):
        manifest=site_manifest()
        self.assertEqual(rows_for(manifest, [], date(2026,12,22),21),[])
        with self.assertRaisesRegex(ValueError,"Invalid review lead"):
            rows_for(manifest, [], date(2026,12,22),91)
        result=report(date(2026,12,22),21)
        self.assertTrue(result["release_selection_validated"])
        self.assertEqual(sum(result["state_counts"].values()),result["claim_count"])
        self.assertEqual(sum(result["effective_expiry_counts"].values()),result["claim_count"])
        self.assertTrue(result["excluded_scope"])
        self.assertTrue(all(set(r["routes"])=={"en","fr"} for r in result["rows"]))
        self.assertTrue(all(r["state"]!="unknown" for r in result["rows"]))
        self.assertEqual(len({(r["registry"],r["owner"],r["context"]) for r in result["rows"]}),result["claim_count"])
        exact=next(r for r in result["rows"] if r["owner"]=="cap-antibes-coastal-path" and r["context"]=="section-1/claim-1")
        self.assertEqual((exact["state"],exact["effective_expires_on"],exact["fallback_kind"]),("stale","2026-12-21","withdraw"))
        admission=[r for r in result["rows"] if r["registry"]=="museum_admission"]
        self.assertEqual(len(admission),12)
        handover=[r for r in result["rows"] if r["registry"]=="accessibility_handover"]
        self.assertEqual(len(handover),8)
        self.assertEqual(result["review_attention_count"],result["state_counts"]["current"])

    def test_future_and_expired_current_claims_match_engine(self):
        prior=report(date(2026,12,21),7)
        self.assertGreater(prior["state_counts"]["future"],0)
        # After the Dec 29 market and venue review windows have ended,
        # the two Picasso takedown claims are still current through Jan 24.
        after=report(date(2027,1,20),7)
        active = [r for r in after["rows"] if r["state"] == "current"]
        self.assertEqual({(r["owner"], r["source_id"]) for r in active}, {
            ("antibes-month-1", "picasso-january-takedown-2027"),
            ("picasso-museum-antibes", "picasso-january-takedown-2027"),
        })
        self.assertEqual(len(active), 2)
        self.assertEqual(after["state_counts"]["stale"], after["claim_count"] - 2)
        self.assertGreater(after["review_attention_count"],0)
        self.assertLess(after["review_attention_count"],after["claim_count"])
