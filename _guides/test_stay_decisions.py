from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import SITE, build, eligible_data, site_manifest
from stay_decisions import select
from verify_stay_decisions_export import MODULES, NEW


class StayDecisionTests(unittest.TestCase):
    def setUp(self):
        self.m = site_manifest()
        self.c = self.m["stay_decisions"]
        self.d = date(2026,12,19)

    def test_bad_evidence_and_unavailable_owners(self):
        with self.assertRaisesRegex(ValueError, "property claim missing"):
            select(self.c, [], self.d, "")
        bad = deepcopy(self.c)
        bad["sources"]["old-antibes"]["url"] = "https://www.antibesjuanlespins.com.example.org"
        with self.assertRaisesRegex(ValueError, "source record"):
            select(bad, [], self.d, (SITE/"index.html").read_text())
        pages,modules,report = select(self.c, [], self.d, (SITE/"index.html").read_text())
        self.assertEqual(pages,[])
        self.assertEqual(modules,{})
        self.assertTrue(report["property-amenities"]["current"])

    def test_rendered_owners_and_evidence_age_without_dated_claim(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,stale,preview=(root/x for x in ("fresh","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            after=build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True)
            self.assertEqual(report["stay_decisions"]["modules"],8)
            self.assertTrue(all(not x["current"] for x in after["stay_decisions"]["sources"].values()))
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live)
                self.assertIn('hreflang="fr"',live)
                self.assertNotIn("2027",live)
                self.assertIn("noindex,follow",(preview/path).read_text())
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="stay-planning">'),1)
                fr=path.startswith("fr/")
                self.assertIn('href="/fr/outils/itineraire.html"' if fr else 'href="/tools/itinerary.html"',html)
                self.assertIn('href="/contact.html?lang=fr#enquiry"' if fr else 'href="/contact.html#enquiry"',html)
                self.assertIn('class="stay-planning"',(stale/path).read_text())

if __name__ == "__main__":
    unittest.main()
