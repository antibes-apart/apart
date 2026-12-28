"""Dated local ticket-sales notice: exact existing owner and withdrawal."""
from datetime import date
import unittest

from build import site_manifest
from source_review_queue import report
from travel_guides import read_sources, render_claim

IDS = {"envibus-year-end-sales-notice", "envibus-year-end-mobile-purchase"}
ROUTES = {"en": "/guides/french-riviera-transport-pass.html",
          "fr": "/fr/guides/pass-transports-cote-azur.html"}

class EnvibusYearEndTests(unittest.TestCase):
    def test_exact_owner_explicit_end_and_source_scope(self):
        for day,state in [(date(2026,12,27),"future"), (date(2026,12,28),"current"),
                          (date(2026,12,31),"current"), (date(2027,1,4),"current"),
                          (date(2027,1,5),"stale")]:
            with self.subTest(day=day):
                rows=[r for r in report(day,7)["rows"] if r["source_id"] in IDS]
                self.assertEqual(len(rows),2)
                self.assertEqual({r["source_id"] for r in rows},IDS)
                self.assertTrue(all(r["owner"]=="riviera-transport-pass" and r["routes"]==ROUTES
                                    and r["state"]==state and r["fallback_kind"]=="withdraw"
                                    and r["effective_expires_on"]=="2027-01-04" for r in rows))
                if state=="stale":
                    self.assertTrue(all(r["attention"]=="historical_scope_ended" for r in rows))

    def test_rendered_claims_and_links_expire_together(self):
        raw=site_manifest()["travel_guides"]
        sources=read_sources(raw["sources"])
        claims=[c for sec in raw["guides"]["riviera-transport-pass"]["sections"]
                for c in sec["claims"] if c["source"] in IDS]
        self.assertEqual(len(claims),2)
        for claim in claims:
            for lang in ROUTES:
                for day,visible in [(date(2026,12,27),False),(date(2026,12,28),True),
                                    (date(2026,12,29),True),(date(2026,12,31),True),
                                    (date(2027,1,4),True),(date(2027,1,5),False)]:
                    result=render_claim(claim,sources,lang,day,False)
                    if visible:
                        self.assertIn(sources[claim["source"]].url,result)
                        self.assertIn('datetime="2027-01-04"',result)
                    else:
                        self.assertEqual(result,"")
