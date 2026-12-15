import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import build
import cannes_events


def dt(s):
    return build.parse_date(s)


class CannesPreviewTests(unittest.TestCase):
    def setUp(self):
        self.manifest = build.site_manifest()
        self.snapshot = build.eligible_data(dt("2026-12-15"))

    def test_exact_cohort_and_bilingual_noindex_preview(self):
        with TemporaryDirectory() as work:
            output = Path(work) / "preview"
            report = build.build(output, self.manifest, self.snapshot, preview=True, cannes_candidate=True)
            about = (output / "about.html").read_text()
            sitemap = (output / "sitemap.xml").read_text()
            routes = []
            for event in self.manifest["cannes"]["events"]:
                self.assertFalse(report[event["id"]]["release_approved"])
                for lang, page in event["locales"].items():
                    route = page["route"]
                    routes.append(route)
                    content = (output / route[1:]).read_text()
                    with self.subTest(route=route):
                        self.assertIn(f'<html lang="{lang}">', content)
                        self.assertIn('content="noindex,follow"', content)
                        self.assertNotIn('rel="canonical"', content)
                        self.assertIn('data-enquiry-surface="guide"', content)
                        self.assertIn('/contact.html', content)
                        self.assertIn('train/horaires/antibes/cannes', content)
                        self.assertIn('train/horaires/cannes/antibes', content)
                        self.assertIn(f'href="{route}"', about)
                        self.assertNotIn(route, sitemap)
                        other = "fr" if lang == "en" else "en"
                        self.assertIn(f'href="{event["locales"][other]["route"]}"', content)
            self.assertEqual(len(routes), 10)
            self.assertEqual(len(set(routes)), 10)

    def test_release_prohibits_candidate_flag_and_keeps_all_routes_out(self):
        with TemporaryDirectory() as work:
            output = Path(work) / "release"
            with self.assertRaisesRegex(ValueError, "preview-only"):
                build.build(output, self.manifest, self.snapshot, release_requested=True, cannes_candidate=True)
            self.assertFalse(output.exists())
            build.build(output, self.manifest, self.snapshot, release_requested=True)
            for event in self.manifest["cannes"]["events"]:
                for page in event["locales"].values():
                    self.assertFalse((output / page["route"][1:]).exists())
                    self.assertNotIn(page["route"], (output / "sitemap.xml").read_text())

    def test_source_disagreement_omits_mipim_date(self):
        pages, report = cannes_events.select(self.manifest["cannes"], dt("2026-12-15"))
        self.assertEqual(report["mipim"]["edition_state"], "unconfirmed")
        body = dict((f["id"], text) for f, text in pages)
        self.assertNotIn("<time", body["mipim"]["en"])
        self.assertIn("different start dates", body["mipim"]["en"])
        self.assertIn('datetime="2027-05-11"', body["film"]["en"])

    def test_expired_review_removes_dates_and_venue(self):
        pages, report = cannes_events.select(self.manifest["cannes"], dt("2026-12-30"))
        self.assertTrue(all(row["edition_state"] == "stale" for row in report.values()))
        for _, body in pages:
            self.assertNotIn("<time", body["en"])
            self.assertNotIn("Palais des Festivals.", body["en"])
            self.assertIn("Recheck", body["en"])

    def test_unofficial_source_and_missing_locale_rejected(self):
        invalid = copy.deepcopy(self.manifest["cannes"])
        invalid["sources"]["film"][1] = "https://example.com/festival"
        with self.assertRaisesRegex(ValueError, "Unofficial"):
            cannes_events.select(invalid, dt("2026-12-15"))
        invalid = copy.deepcopy(self.manifest["cannes"])
        del invalid["events"][0]["locales"]["fr"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            cannes_events.select(invalid, dt("2026-12-15"))


if __name__ == "__main__":
    unittest.main()
