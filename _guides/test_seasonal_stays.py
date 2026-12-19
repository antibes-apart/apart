from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from seasonal_stays import generate, season_for
from verify_seasonal_stays_export import MODULES, NEW

class SeasonalTests(unittest.TestCase):
    def setUp(self):
        self.m=site_manifest()
        self.c=self.m["seasonal_stays"]
        self.d=date(2026,12,19)

    def test_exact_month_boundary_and_provenance(self):
        self.assertEqual([season_for(i) for i in range(1,13)],
            ["winter","winter","spring","spring","spring","summer","summer","summer","autumn","autumn","autumn","winter"])
        with self.assertRaisesRegex(ValueError,"Invalid month"):
            season_for(13)
        self.assertEqual(generate(self.c,self.m["travel_guides"]["climate"],[],self.d)[:2],([],{}))
        bad=deepcopy(self.m["travel_guides"]["climate"])
        bad["license"]="unknown"
        with self.assertRaisesRegex(ValueError,"climate provenance"):
            generate(self.c,bad,[],self.d)

    def test_stale_and_new_year_output_has_no_edition_forecast(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,january,stale,preview=(root/x for x in ("fresh","january","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            build(january,self.m,eligible_data(date(2027,1,1)),release_requested=True)
            after=build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True,
                  annual_candidate=True,cannes_candidate=True,festive_candidate=True)
            self.assertEqual(report["seasonal_stays"]["modules"],12)
            self.assertTrue(all(not s["current"] for s in after["seasonal_stays"]["sources"].values()))
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertEqual(live,(january/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live); self.assertIn('hreflang="fr"',live)
                self.assertEqual(live.count('class="annual-season"'),4)
                self.assertIn("1991–2020",live)
                self.assertIn("data.gouv.fr/datasets/donnees-climatologiques",live)
                self.assertNotRegex(live,r"datetime=|2027|°C|€|\b\d+\s*(?:min|km)")
                self.assertIn("noindex,follow",(preview/path).read_text())
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="annual-planning">'),1)
                self.assertIn('class="annual-planning"',(preview/path).read_text())
                self.assertIn('class="annual-planning"',(stale/path).read_text())

if __name__=="__main__":
    unittest.main()
