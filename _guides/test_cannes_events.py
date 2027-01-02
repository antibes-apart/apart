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

    def test_release_scoped_fresh_and_expired(self):
        data = self.manifest["cannes"]
        routes = {p["route"] for e in data["events"] for p in e["locales"].values()}
        from xml.etree import ElementTree as XML
        def sitemap(directory):
            return {n.text for n in XML.parse(directory / "sitemap.xml").findall(".//{*}loc")}
        with TemporaryDirectory() as work:
            root = Path(work)
            with self.assertRaisesRegex(ValueError, "preview-only"):
                build.build(root / "bad", self.manifest, self.snapshot,
                            release_requested=True, cannes_candidate=True)
            unapproved = copy.deepcopy(self.manifest)
            unapproved.pop("cannes_release")
            unapproved.pop("annual_release", None)
            approved = {**self.manifest}
            approved.pop("annual_release", None)
            build.build(root / "base", unapproved, self.snapshot, release_requested=True)
            for name, date, pages_source in (("source", "2026-12-15", True),
                                             ("fresh", "2026-12-15", False),
                                             ("stale", "2026-12-30", False),
                                             ("future-review", "2026-12-14", False)):
                output = root / name
                report = build.build(output, approved, build.eligible_data(dt(date)),
                                     release_requested=True, render_pages=not pages_source)
                self.assertEqual(len(sitemap(output)), len(sitemap(root / "base")) + len(routes))
                self.assertEqual(sitemap(output) - sitemap(root / "base"),
                                 {build.ORIGIN + p for p in routes})
                for event in data["events"]:
                    self.assertTrue(report[event["id"]]["release_approved"])
                    for lang, page in event["locales"].items():
                        p = page["route"]
                        html = (output / p[1:]).read_text()
                        self.assertIn(f'rel="canonical" href="{build.ORIGIN}{p}"', html)
                        for other, alt in event["locales"].items():
                            self.assertIn(f'hreflang="{other}" href="{build.ORIGIN}{alt["route"]}"', html)
                        self.assertNotIn("noindex", html)
                        self.assertIn('data-enquiry-surface="guide"', html)
                        self.assertIn('/contact.html', html)
                        if event["id"] == "mipim" and pages_source:
                            # The independently reviewed MIPIM module is gated until January 2.
                            self.assertIn("event_review_day >= 20270102", html)
                        elif event["id"] == "mipim" or name in {"stale", "future-review"}:
                            self.assertNotIn("<time", html)
                        elif not pages_source:
                            self.assertIn("<time", html)
                        if pages_source:
                            self.assertIn("site.time", html)
                            self.assertIn("cannes_day <= 20261229", html)
                if name == "source":
                    for p in (root / "base").rglob("*"):
                        if p.is_file() and p.name not in {"about.html", "sitemap.xml"}:
                            self.assertEqual(p.read_bytes(), (output / p.relative_to(root / "base")).read_bytes())

    def test_release_rejects_unpinned_route_or_mipim_date(self):
        invalid = copy.deepcopy(self.manifest)
        invalid["cannes_release"]["routes"]["film"]["fr"] = "/wrong.html"
        with self.assertRaisesRegex(ValueError, "pin the exact cohort"):
            cannes_events.select(invalid["cannes"], dt("2026-12-15"), approval=invalid["cannes_release"])
        invalid = copy.deepcopy(self.manifest)
        invalid["cannes"]["events"][0]["dates"] = ["2027-03-15", "2027-03-16"]
        with self.assertRaisesRegex(ValueError, "date-free"):
            cannes_events.select(invalid["cannes"], dt("2026-12-15"), approval=invalid["cannes_release"])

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

