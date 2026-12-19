"""Small graph tests; a partial release never generates a thin topic hub."""
from copy import deepcopy
import unittest

from build import site_manifest
from semantic_navigation import inject, registry


class SemanticNavigation(unittest.TestCase):
    def setUp(self):
        manifest = site_manifest()
        self.graph = manifest["semantic_navigation"]
        self.guides = manifest["travel_guides"]["guides"]
        self.pairs = {key: pair["locales"] for key, pair in self.guides.items()}

    def selection(self, skip=()):
        return [({"id": key, "locales": loc}, {"en": "", "fr": ""}) for key, loc in self.pairs.items() if key not in skip]

    def test_partial_source_only_emits_no_hub_or_links(self):
        self.assertEqual(inject(self.graph, self.selection({"biot"})), ([], {}))

    def test_same_language_edges_and_escape(self):
        graph = deepcopy(self.graph)
        graph["hubs"][0]["decisions"][0]["why"]["en"] = '<b>Itinerary & textiles</b>'
        snips, links = inject(graph, self.selection())
        self.assertEqual(len(snips), 1)
        self.assertIn("&lt;b&gt;Itinerary &amp; textiles&lt;/b&gt;", snips[0][1]["en"])
        self.assertEqual(len(links), 16)
        for route, html in links.items():
            self.assertNotIn(f'href="{route}"', html)
            self.assertNotIn('href="/guides/' if route.startswith('/fr/') else 'href="/fr/', html)
        self.assertIn("antibes-vs-monaco", registry(graph))

    def test_unknown_and_duplicate_edges_fail_closed(self):
        bad = deepcopy(self.graph)
        bad["context_pairs"].append(["mougins-museums", "not-a-page"])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            inject(bad, self.selection())
        bad = deepcopy(self.graph)
        bad["context_pairs"].append(list(reversed(bad["context_pairs"][0])))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            inject(bad, self.selection())
