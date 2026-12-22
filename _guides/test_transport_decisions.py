from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import SITE, build, eligible_data, site_manifest
from transport_decisions import select
from verify_transport_decisions_export import MODULES, NEW


class TransportDecisionTests(unittest.TestCase):
    def setUp(self):
        self.m = site_manifest()
        self.c = self.m["transport_decisions"]
        self.d = date(2026,12,19)
        self.home = (SITE/"index.html").read_text()

    def test_graph_requires_real_evidence_and_unpriced_legs(self):
        self.assertEqual((len(self.c["nodes"]),len(self.c["legs"]),len(self.c["sources"])),(10,7,10))
        bad=deepcopy(self.c)
        bad["legs"]["airport"]["fare"]="nonverified"
        with self.assertRaisesRegex(ValueError,"invent distance"):
            select(bad,[],self.d,self.home)
        bad=deepcopy(self.c)
        bad["legs"]["airport"]["to"]="imaginary-station"
        with self.assertRaisesRegex(ValueError,"Unknown or self-loop"):
            select(bad,[],self.d,self.home)
        with self.assertRaisesRegex(ValueError,"parking statement"):
            select(self.c,[],self.d,"")
        self.assertEqual(select(self.c,[],self.d,self.home)[:2],([],{}))

    def test_graph_sources_age_but_safe_public_output_does_not_change(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,stale,preview=(root/x for x in ("fresh","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            after=build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True)
            self.assertEqual(report["transport_decisions"]["modules"],6)
            self.assertTrue(all(not x["current"] for x in after["transport_decisions"]["sources"].values()))
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live)
                self.assertIn('hreflang="fr"',live)
                self.assertIn("parkings-et-stationnement",live)
                evergreen=live.split('<section class="transport-decision">',1)[1].split("</section>",1)[0]
                self.assertNotRegex(evergreen,r"2027|€|\b\d+\s*(?:min|km)")
                self.assertIn("noindex,follow",(preview/path).read_text())
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="transport-resolution">'),1)
                fr=path.startswith("fr/")
                self.assertIn('href="/fr/outils/itineraire.html"' if fr else 'href="/tools/itinerary.html"',html)
                self.assertIn('href="/contact.html?lang=fr#enquiry"' if fr else 'href="/contact.html#enquiry"',html)
                self.assertIn('class="transport-resolution"',(stale/path).read_text())
                self.assertIn('class="transport-resolution"',(preview/path).read_text())

if __name__ == "__main__":
    unittest.main()
