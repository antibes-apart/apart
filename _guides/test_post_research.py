from collections import Counter
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, eligible_data, site_manifest
from canonical_inventory import construct
from post_research_links import inject
from verify_post_research_export import PATHS


class PostResearchTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.config = self.manifest["post_research_links"]
        self.day = date(2026, 12, 22)

    def test_inventory_and_context_links_exact_owners(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "release"
            selected = []
            build(out, self.manifest, eligible_data(self.day), release_requested=True, inventory=selected)
            rows = construct(out, self.day)
            self.assertEqual(len(rows), 199)
            self.assertEqual(Counter(row[1] for row in rows), {"en": 101, "fr": 98})
            self.assertEqual(Counter(row[7] for row in rows), {"": 173, "A": 6, "B": 4, "C": 8, "D": 2, "E": 6})
            by_owner = {family["id"]: family for family in selected}
            for item in self.config["links"]:
                for lang in ("fr", "en"):
                    origin = by_owner[item["source"]]["locales"][lang]["route"].lstrip("/")
                    target = by_owner[item["target"]]["locales"][lang]["route"]
                    self.assertIn(origin, PATHS | {"guides/antibes-with-toddlers.html", "fr/guides/antibes-avec-enfants-en-bas-age.html", "guides/french-riviera-family-nature-science.html", "fr/guides/cote-azur-famille-nature-sciences.html"})
                    html = (out / origin).read_text()
                    self.assertEqual(html.count(f'href="{target}"'), 1)
                    self.assertEqual(html.count('class="post-research-link"'), sum(e["source"] == item["source"] for e in self.config["links"]))
                    self.assertTrue((out / target.lstrip("/")).exists())
            # The inventory must reject even one changed alternate.
            broken = out / "guides/antibes-in-february.html"
            broken.write_text(broken.read_text().replace('hreflang="fr"', 'hreflang="de"'))
            with self.assertRaisesRegex(ValueError, "alternate"):
                construct(out, self.day)

    def test_links_hold_without_target_and_reject_duplicate_and_untranslated(self):
        self.assertEqual(inject(self.config, [], {}), {})
        bad = deepcopy(self.config)
        bad["links"].append(deepcopy(bad["links"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            inject(bad, [], {})
        bad = deepcopy(self.config)
        bad["links"][0]["anchor"]["fr"] = bad["links"][0]["anchor"]["en"]
        with self.assertRaisesRegex(ValueError, "translated"):
            inject(bad, [], {})
