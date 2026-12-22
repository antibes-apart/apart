"""Existing owners, no historical cohort changes and no commercial edits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from build import build, eligible_data, parse_date, site_manifest, ORIGIN
from post_research_links import inject
from verify_culture_transport_export import PAIRS, PATHS, verify
from verify_travel_export import files

class CultureTransportLinksTests(unittest.TestCase):
    def test_exact_existing_owner_links_fresh_and_expired(self):
        manifest=site_manifest()
        with TemporaryDirectory() as work:
            for day in ("2026-12-22","2027-01-13"):
                base=Path(work)/(day+"-base")
                out=Path(work)/day
                build(base,{k:v for k,v in manifest.items() if k!="culture_transport_links"},eligible_data(parse_date(day)),release_requested=True)
                build(out,manifest,eligible_data(parse_date(day)),release_requested=True)
                verify(base,out,expected_count=177)
                for owner,pair in PAIRS.items():
                    for lang,path in pair.items():
                        html=(out/path).read_text()
                        self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"',html)
                        for locale,alt in pair.items():
                            self.assertIn(f'hreflang="{locale}" href="{ORIGIN}/{alt}"',html)
                        self.assertIn("/contact.html",html)
                        if owner=="five-day-cultural-stay":
                            self.assertEqual(html.count('class="stay-day"'),5)
                            self.assertIn("/tools/holiday-budget.html" if lang=="en" else "/fr/outils/budget-vacances.html",html)

    def test_incomplete_owners_fail_closed_without_broken_links(self):
        config=site_manifest()["culture_transport_links"]
        self.assertEqual(inject(config, [], {}), {})
        self.assertEqual({(x["source"],x["target"]) for x in config["links"]},
          {(a,b) for a,b in (("five-day-cultural-stay","riviera-transport-pass"),
              ("nice-cimiez-museums","riviera-transport-pass"),("riviera-transport-pass","five-day-cultural-stay"),
              ("riviera-transport-pass","nice-cimiez-museums"))})
