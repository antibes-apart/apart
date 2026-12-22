"""Offline synthetic ranking and source-review safeguards, not measured SEO results."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from measure_cohorts import ORIGIN, digest
from link_review import shortlist, MIN_WEAK_IMPRESSIONS

DAY = date(2026, 12, 25)


def row(clicks, impressions, position):
    return {"clicks": clicks, "impressions": impressions, "ctr": clicks / impressions if impressions else 0,
            "position": position}


class LinkReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.owners, self.pages, self.now, self.old = {}, {}, {}, {}

    def add(self, name, clicks, impressions, position, lang="en", concept="rail", status="valid", link=None,
            intent=None, route=None):
        route = route or ("/fr/guides/" if lang == "fr" else "/guides/") + name + ".html"
        url = ORIGIN + route
        file = self.root / route.lstrip("/")
        file.parent.mkdir(parents=True, exist_ok=True)
        body = '<html><body>' + ('<a href="' + link + '">Already linked</a>' if link else '') + '</body></html>'
        file.write_text(body)
        self.owners[url] = {"intent_owner": intent or name, "language": lang, "concepts": concept}
        self.pages[url] = {"owner": intent or name, "language": lang, "sha256": digest(file.read_bytes()),
                           "current": True, "sources": {"https://example.test/": [
                            {"reviewed": "2026-12-22", "expires": "2027-01-12", "current": True}]}}
        if status == "stale":
            self.pages[url]["sources"]["https://example.test/"][0]["expires"] = "2026-12-24"
        elif status == "changed":
            file.write_text(body + "changed")
        elif status == "mismatch":
            self.pages[url]["owner"] = "different"
        self.now[url] = None if clicks is None else row(clicks, impressions, position)
        self.old[url] = None
        return url

    def audit(self, truncated=False):
        windows = {name: {"scope": {"startDate":"2026-11-24","endDate":"2026-12-21"},
                          "pages": rows, "unmatched":0, "truncated": truncated and name=="current"}
                   for name, rows in [("current", self.now), ("previous", self.old)]}
        return shortlist({"data":{"pages":self.pages}}, self.owners, windows, DAY, self.root)

    def test_legacy_or_suppressed_rows_do_not_create_authority(self):
        self.add("home", 0, 5, 1, route="/index.html")
        missing = shortlist({"data":{}}, {}, None, DAY, self.root)
        self.assertEqual(missing["status"], "page-only-evidence-unavailable")
        self.assertIsNone(missing["observed_current_pages"])
        self.assertEqual(missing["candidate_pairs"], [])
        self.add("suppressed", None, None, None)
        self.add("weak_tiny", 0, MIN_WEAK_IMPRESSIONS - 1, 10)
        result = self.audit()
        self.assertEqual(result["authority"], [])
        self.assertEqual(result["weak"], [])
        self.assertEqual(result["missing_current_pages"], 1)
        self.assertEqual(result["candidate_pairs"], [])

    def test_deterministic_bounded_same_language_review_candidates(self):
        target = self.add("weak", 0, 7, 12)
        donors = [self.add("strong" + str(i), i + 1, 20, 2) for i in range(12)]
        self.add("other-language", 100, 110, 2, lang="fr")
        self.add("unrelated", 99, 110, 2, concept="beach")
        self.add("protected", 98, 110, 2, route="/about.html")
        result = self.audit()
        self.assertEqual(len(result["authority"]), 10)
        self.assertEqual(len(result["weak"]), 1)
        self.assertEqual(result["weak"][0]["canonical"], target)
        self.assertEqual([x["linking_page"] for x in result["candidate_pairs"]], donors[-3:][::-1])
        self.assertTrue(all(x["anchor"] is None and x["placement"] is None and x["draft_sentence"] is None
                            for x in result["candidate_pairs"]))

    def test_existing_literal_link_same_owner_stale_and_changed_withheld(self):
        target = self.add("weak", 0, 7, 15, intent="shared")
        self.add("already-linked", 6, 8, 2, link="../guides/weak.html?tracking=x#details")
        self.add("same-owner", 5, 9, 2, intent="shared")
        self.add("old", 4, 9, 2, status="stale")
        self.add("edited", 3, 10, 2, status="changed")
        self.add("wrong", 2, 10, 2, status="mismatch")
        self.add("no-shared-concept", 1, 10, 2, concept="different")
        result = self.audit()
        self.assertEqual(result["literal_existing_links_excluded"], 1)
        self.assertEqual(result["candidate_pairs"], [])
        statuses = {x["editorial_status"] for x in result["authority"]}
        self.assertTrue({"source-bytes-changed", "source-scope-not-current", "source-owner-mismatch"} <= statuses)

    def test_position_bounds_and_weak_cap(self):
        self.add("position-low", 0, 5, 7.99)
        self.add("position-high", 0, 5, 30.01)
        self.add("zero", 0, 0, 20)
        a = self.add("position8", 0, 100, 8)
        b = self.add("position30", 0, 99, 30)
        for i in range(20):
            self.add("weak" + str(i), 0, i + 5, 17)
        result = self.audit()
        self.assertEqual(len(result["weak"]), 15)
        self.assertEqual([x["canonical"] for x in result["weak"]][:2], [a, b])
        self.assertEqual(result["authority"], [])

    def test_truncated_windows_reject(self):
        self.add("guide", 3, 9, 10)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.audit(truncated=True)


if __name__ == "__main__":
    unittest.main()
