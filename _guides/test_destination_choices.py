from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from destination_choices import generate
from verify_destination_choices_export import MODULES, NEW


class DestinationChoicesTests(unittest.TestCase):
    def setUp(self):
        self.m=site_manifest()
        self.c=self.m["destination_choices"]
        self.d=date(2026,12,19)

    def test_refuse_missing_last_mile_or_untrusted_link(self):
        self.assertEqual(generate(self.c,[],self.d)[:2],([],{}))
        bad=deepcopy(self.c)
        bad["destinations"][0]["transport_source"]="var-missing"
        with self.assertRaisesRegex(ValueError,"distinct place and transport"):
            generate(bad,[],self.d)
        bad=deepcopy(self.c)
        bad["sources"]["valbonne-bus"]["url"]="https://www.envibus.fr.example.org"
        with self.assertRaisesRegex(ValueError,"Unverified"):
            generate(bad,[],self.d)

    def test_stale_output_does_not_invent_transit_or_opening(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,stale,preview=(root/x for x in ("fresh","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            after=build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True)
            self.assertEqual(report["destination_choices"]["modules"],10)
            self.assertTrue(all(not s["current"] for s in after["destination_choices"]["sources"].values()))
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live)
                self.assertIn('hreflang="fr"',live)
                self.assertEqual(live.count('<h3>'),3)
                for source in (("le-dramont-87757542","www.var.gouv.fr") if "dramont" in path else ("www.envibus.fr/le-reseau/ligne/ligne-10","www.ville-valbonne.fr")):
                    self.assertIn(source,live)
                static_block=live.split('<section class="destination-choice">',1)[1].split("</section>",1)[0]
                self.assertNotRegex(static_block,r"2027|datetime=|€|\b\d+\s*(?:min|km)")
                if "dramont" not in path:
                    self.assertNotRegex(live,r"2027|datetime=|€|\b\d+\s*(?:min|km)")
                self.assertIn("noindex,follow",(preview/path).read_text())
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="destination-planning">'),1)
                self.assertIn('class="destination-planning"',(preview/path).read_text())
                self.assertIn('class="destination-planning"',(stale/path).read_text())


    def test_dramont_notice_has_its_own_inclusive_review_window(self):
        routes=[path for path in NEW if "dramont" in path]
        with TemporaryDirectory() as work:
            for day, live in (("2026-12-28",False),("2026-12-29",True),
                              ("2027-01-12",True),("2027-01-13",False)):
                out=Path(work)/day
                report=build(out,self.m,eligible_data(date.fromisoformat(day)),release_requested=True,render_pages=True)
                for key in ("dramont-tourism","dramont-access"):
                    self.assertEqual(report["destination_choices"]["sources"][key]["current"],live)
                    self.assertTrue(report["destination_choices"]["sources"][key]["dated_public_claim"])
                for route in routes:
                    html=(out/route).read_text()
                    fr=route.startswith("fr/")
                    marker=("650 mètres" if fr else "650 metres")
                    fallback=("Vérifiez le dernier avis de Saint-Raphaël" if fr else "Check the latest Saint-Raphaël trail notice")
                    self.assertEqual(marker in html,live)
                    self.assertEqual(fallback in html,not live)
                    self.assertIn("randonnee-le-sentier-du-littoral",html)
                    self.assertIn("randonnee-cap-dramont",html)

if __name__=="__main__":
    unittest.main()
