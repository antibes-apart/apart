from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from stay_itineraries import options, select
from verify_flexible_stay_export import MODULES, NEW


class FlexibleStayTests(unittest.TestCase):
    def setUp(self):
        self.m=site_manifest()
        self.c=self.m["stay_itineraries"]
        self.d=date(2026,12,19)

    def test_reject_outbound_boundary_and_consecutive_outings(self):
        c=deepcopy(self.c)
        p=next(x for x in c["plans"] if x["theme"]=="short-weekend")
        p["sequence"][0]["guide"]="grasse"
        with self.assertRaisesRegex(ValueError,"must stay local"):
            select(c,[])
        c=deepcopy(self.c)
        p=next(x for x in c["plans"] if x["theme"]=="coast-markets")
        p["sequence"][3]["phase"]="outing"
        with self.assertRaisesRegex(ValueError,"local breaks"):
            select(c,[])
        self.assertEqual(options(self.m["stay_options"],[],self.d)[0],{})

    def test_approved_plan_links_remain_date_safe_and_noindex_in_preview(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,stale,preview=(root/x for x in ("fresh","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            after=build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True)
            self.assertEqual(report["stay_options"]["surfaces"],12)
            self.assertTrue(all(not x["current"] for x in after["stay_options"]["sources"].values()))
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live)
                self.assertIn('hreflang="fr"',live)
                self.assertIn('meteofrance.com/previsions-meteo-france/antibes/06600',live)
                self.assertNotRegex(live,r"2027|€|\b\d+\s*(?:min|km)")
                self.assertIn("noindex,follow",(preview/path).read_text())
                self.assertEqual(live.count('class="stay-day"'), 2 if "weekend" in path or "week-end" in path else 7)
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="stay-options">'),1)
                self.assertIn('<section class="stay-options">',(preview/path).read_text())

if __name__=="__main__":
    unittest.main()
