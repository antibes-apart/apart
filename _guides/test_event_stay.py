from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from event_stay import editions
from verify_event_stay_export import MODULES, NEW


class EventStayTests(unittest.TestCase):
    def setUp(self):
        self.m=site_manifest()
        self.c=self.m["event_stay"]
        self.d=date(2026,12,19)

    def test_conflict_agreement_uncertainty_and_inclusive_review(self):
        now=editions(self.c,self.d)
        self.assertEqual(now["games"], {"status":"corroborated","window":["2027-02-26","2027-02-28"],"public_dates":False})
        self.assertEqual(now["lions"]["window"], ["2027-06-21","2027-06-25"])
        for event in ("mipim","series"):
            self.assertEqual(now[event]["status"],"conflict")
            self.assertIsNone(now[event]["window"])
        self.assertTrue(all(now[x]["status"]=="unconfirmed" for x in ("jazz","voiles","art-fair")))
        renewed=editions(self.c,date(2027,1,12))
        self.assertEqual(renewed["series"]["window"],["2027-02-12","2027-02-17"])
        self.assertEqual(renewed["games"],now["games"])
        for key in ("mipim","lions","jazz","voiles","art-fair"):
            self.assertEqual(renewed[key],now[key])
        renewed=editions(self.c,date(2027,1,13))
        self.assertEqual(renewed["series"]["window"],["2027-02-12","2027-02-17"])
        self.assertEqual(renewed["games"]["window"],["2027-02-26","2027-02-28"])
        self.assertTrue(all(x["status"]=="stale" and x["window"] is None
                            for x in editions(self.c,date(2027,1,17)).values()))

    def test_official_cancellation_does_not_render_new_route(self):
        c=deepcopy(self.m)
        row=c["event_stay"]["editions"]["games"]["observations"][0]
        row.update(state="cancelled",window=None)
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"candidate"
            result=build(out,c,eligible_data(self.d),release_requested=True)
            self.assertEqual(result["event_stay"]["editions"]["games"]["status"],"cancelled")
            self.assertFalse((out/"guides/cannes-games-festival-from-antibes.html").exists())
            self.assertEqual(editions(c["event_stay"], date(2027,1,13))["games"]["status"],"cancelled")
            self.assertTrue((out/"guides/canneseries-screening-from-antibes.html").exists())

    def test_fresh_stale_public_output_and_noindex_journeys(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,stale,preview=(root/x for x in ("fresh","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True,
                  annual_candidate=True,cannes_candidate=True)
            self.assertEqual(report["event_stay"]["modules"],8)
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live)
                self.assertIn('hreflang="fr"',live)
                if "canneseries" in path or "games-festival" in path or "festival-des-jeux" in path or "canneseries-projection" in path:
                    self.assertIn("event-edition-review",live)
                    self.assertIn("event_review_day",live)
                else:
                    self.assertNotRegex(live,r"2027|datetime=|€|\b\d+\s*(?:min|km)")
                self.assertIn("noindex,follow",(preview/path).read_text())
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="event-stay-planning">'),1)
                self.assertIn('class="event-stay-planning"',(preview/path).read_text())
                self.assertIn('class="event-stay-planning"',(stale/path).read_text())

if __name__=="__main__":
    unittest.main()
