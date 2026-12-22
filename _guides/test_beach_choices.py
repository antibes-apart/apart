from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import DATA, build, eligible_data, read_json, site_manifest
from beach_choices import generate
from verify_beach_choices_export import MODULES, NEW


class BeachChoicesTests(unittest.TestCase):
    def setUp(self):
        self.m=site_manifest()
        self.c=self.m["beach_choices"]
        self.d=date(2026,12,22)
        self.projection=read_json(DATA / "beaches-public.json")

    def test_explicit_unknowns_and_false_sources_are_not_silently_rendered(self):
        # Unknown values still render as unknown, never as absent; actual
        # Fontonne now has separate reviewed municipal aid-post evidence.
        trial=deepcopy(self.m)
        unknown=[x for x in trial["beach_choices"]["beaches"] if x["name"]=="Fontonne"][0]["facts"]
        unknown["supervision"]=None
        unknown["facilities"]=None
        with TemporaryDirectory() as tmp:
            output=Path(tmp)/"unknown"
            build(output,trial,eligible_data(self.d),release_requested=True,render_pages=True)
            html=(output/"guides/antibes-sand-or-pebble-beaches.html").read_text()
            fontonne=html.split("<h3>Fontonne</h3>",1)[1].split("</article>",1)[0]
            self.assertEqual(fontonne.count("Not confirmed; check the municipality."),2)
        self.assertEqual(generate(self.c,[],self.d,projection=self.projection)[:2],([],{}))
        bad=deepcopy(self.c)
        bad["beaches"][0]["facts"]["supervision"]["source"]="missing"
        with self.assertRaisesRegex(ValueError,"registered source"):
            generate(bad,[],self.d,projection=self.projection)
        bad=deepcopy(self.c)
        bad["beaches"][0]["facts"]["facilities"]["rows"]=["PLAGE DE LA SALIS 1"]
        with self.assertRaisesRegex(ValueError,"mismatched public beach rows"):
            generate(bad,[],self.d,projection=self.projection)
        bad=deepcopy(self.c)
        bad["beaches"][0]["facts"]["surface"]=None
        with self.assertRaisesRegex(ValueError,"distinguish facts"):
            generate(bad,[],self.d,projection=self.projection)

    def test_fresh_stale_public_output_and_noindex_journeys(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            fresh,stale,preview=(root/x for x in ("fresh","stale","preview"))
            report=build(fresh,self.m,eligible_data(self.d),release_requested=True)
            after=build(stale,self.m,eligible_data(date(2027,1,13)),release_requested=True)
            build(preview,{**self.m,"travel_preview": True},eligible_data(self.d),preview=True)
            self.assertEqual(report["beach_choices"]["modules"],8)
            self.assertTrue(all(not s["current"] for s in after["beach_choices"]["sources"].values()))
            for path in NEW:
                live=(fresh/path).read_text()
                self.assertEqual(live,(stale/path).read_text())
                self.assertIn('rel="canonical"',live)
                self.assertIn('hreflang="en"',live)
                self.assertIn('hreflang="fr"',live)
                self.assertEqual(live.count('class="beach-surface" open'),2)
                self.assertEqual(live.count("<article>"),4)
                self.assertEqual(live.count('<table class="travel-choices"'),4)
                for source in ("plage-du-ponteil","plage-de-la-gravette","plage-de-la-fontonne","plage-de-la-salis"):
                    self.assertIn(source,live)
                self.assertNotRegex(live,r"€|\b\d+\s*(?:min|km)")
                self.assertIn("noindex,follow",(preview/path).read_text())
            for path in MODULES:
                html=(fresh/path).read_text()
                self.assertEqual(html.count('<section class="beach-planning">'),1)
                self.assertIn('class="beach-planning"',(preview/path).read_text())
                self.assertIn('class="beach-planning"',(stale/path).read_text())

if __name__=="__main__":
    unittest.main()
