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

    def test_water_quality_season_is_not_live_clearance(self):
        for day in (date(2026,12,27), date(2027,1,18)):
            with TemporaryDirectory() as tmp:
                out=Path(tmp)/"candidate"
                build(out,self.m,eligible_data(day),release_requested=True)
                for lang,marker in (("en","not a same-day swimming clearance"),("fr","ne vaut pas autorisation de baignade le jour même")):
                    page=self.c["page"]["locales"][lang]
                    body=(out/page["route"].lstrip("/")).read_text()
                    self.assertIn(marker,body)
                    self.assertIn("24",body)
                    self.assertIn("2026",body)
                    for key in ("water-quality","municipal-bathing-monitoring","municipal-bathing-season-result"):
                        self.assertIn(self.c["sources"][key]["url"],body)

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

    def test_named_beach_supervision_is_dated_and_only_on_facilities_owner(self):
        path_by_lang={"en":"guides/antibes-public-beach-facilities.html",
                      "fr":"fr/guides/plages-publiques-antibes-equipements.html"}
        markers={"en":("bathing as unsupervised","also listed as unsupervised","distinct seasonal patterns"),
                 "fr":("baignade non surveillée","aussi une baignade non surveillée","périodes saisonnières différentes")}
        sources=("plage-des-ondes","plage-du-crouton-1","grande-plage-de-juan-les-pins")
        with TemporaryDirectory() as tmp:
            for day,active in [(date(2026,12,24),False),(date(2026,12,25),True),
                               (date(2027,1,12),True),(date(2027,1,13),False)]:
                output=Path(tmp)/day.isoformat()
                report=build(output,self.m,eligible_data(day),release_requested=True,render_pages=True)
                for lang,path in path_by_lang.items():
                    html=(output/path).read_text()
                    block=html.split('<div class="beach-supervision">',1)[1].split('</div>',1)[0]
                    self.assertTrue(all(source in block for source in sources))
                    self.assertEqual('2027-01-12' in block,active)
                    # Wording differs slightly between locale; all three named records retained.
                    self.assertEqual(markers[lang][0] in block,active)
                    self.assertEqual(markers[lang][1] in block,active)
                    if active:
                        self.assertIn("Dulys I",block)
                        self.assertIn("Dulys II",block)
                    else:
                        self.assertNotIn("Dulys II",block)
                self.assertEqual(report["beach_choices"]["sources"]["ondes-supervision"]["current"],active)
                self.assertTrue(report["beach_choices"]["sources"]["ondes-supervision"]["dated_public_claim"])
                for path in NEW | (MODULES-set(path_by_lang.values())):
                    self.assertNotIn('class="beach-supervision"',(output/path).read_text())
        bad=deepcopy(self.m)
        bad["beach_choices"]["modules"][0]["dated_decision"]["claims"][0]["source"]="imaginary"
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"registered source and explicit fallback"):
                build(Path(tmp)/"bad",bad,eligible_data(self.d),release_requested=True)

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
