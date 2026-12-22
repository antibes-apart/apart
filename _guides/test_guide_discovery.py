import re
import unittest

from build import site_manifest
from guide_discovery import group_register, render


class GuideDiscovery(unittest.TestCase):
    def test_exact_published_families_fit_intent_groups(self):
        manifest = site_manifest()
        published = {entry["id"] for entry in manifest["families"]}
        for lane in ("festive", "cannes", "annual", "winter", "travel"):
            published.update(manifest[lane + "_release"]["routes"])
        published.add("art-design-day-trips")
        published.update(plan["id"] for plan in manifest["stay_itineraries"]["plans"])
        published.update(item["id"] for item in manifest["annual_comparisons"]["comparisons"])
        published.update(p["id"] for p in manifest["stay_decisions"]["pages"])
        published.add(manifest["transport_decisions"]["decision"]["id"])
        published.update(p["id"] for p in manifest["event_stay"]["pages"])
        published.add(manifest["beach_choices"]["page"]["id"])
        published.update(p["id"] for p in manifest["destination_choices"]["destinations"])
        published.add(manifest["seasonal_stays"]["page"]["id"])
        self.assertEqual(published, group_register().keys())
        self.assertEqual(len(published), 83)

    def test_future_or_partial_releases_keep_all_native_links_once(self):
        markup = render([("en", "/guides/new.html", "Future & now", "future"),
                         ("fr", "/fr/guides/antibes.html", "Noël", "antibes-christmas-market")])
        self.assertEqual(re.findall(r'href="(/[^"]+)"', markup),
                         ["/guides/new.html", "/fr/guides/antibes.html"])
        self.assertIn('id="guides-en-other"', markup)
        self.assertIn('id="guides-fr-events"', markup)
        self.assertIn("Future &amp; now", markup)
        self.assertNotIn("<script", markup)

    def test_duplicate_canonical_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            render([("en", "/guides/a.html", "A", "k"), ("en", "/guides/a.html", "B", "m")])
