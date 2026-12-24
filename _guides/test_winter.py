from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML

import winter
from build import ORIGIN, SITE, build, eligible_data, site_manifest
from test_guides import tree

AS_OF = date(2026, 12, 15)
NICE = "guides/nice-carnival.html"
MENTON = "guides/menton-lemon-festival.html"


class WinterTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.raw = self.manifest["winter"]
        self.families = winter.families(self.raw)
        self.routes = {page["route"][1:] for family in self.families for page in family["locales"].values()}
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def generate(self, name, *, as_of=AS_OF, preview=False):
        target = self.root / name
        report = build(target, self.manifest, eligible_data(as_of), preview=preview,
                       release_requested=not preview, winter_candidate=True)
        return target, report

    def test_sitemap_and_tool_delta_is_only_ten_winter_urls(self):
        preview, _ = self.generate("preview", preview=True)
        target, report = self.generate("candidate")
        baseline = self.root / "ordinary"
        without_winter = {key: value for key, value in self.manifest.items() if key != "winter_release"}
        build(baseline, without_winter, eligible_data(AS_OF), release_requested=True)
        old, new = tree(baseline), tree(target)
        self.assertEqual(new.keys() - old.keys(), self.routes)
        # Exact owner links appear only when their winter destination is selected.
        from post_research_links import render_link
        entries = [item for item in self.manifest["post_research_links"]["links"]
                    if item["source"] == "antibes-month-2"
                    and item["target"] in self.manifest["winter_release"]["routes"]]
        links = {
            self.manifest["travel_release"]["routes"]["antibes-month-2"][lang][1:]: [
                render_link(entry, lang, self.manifest["winter_release"]["routes"][entry["target"]][lang]).encode()
                for entry in entries]
            for lang in ("en", "fr")
        }
        self.assertEqual({path for path in old if old[path] != new[path]}, {"about.html", "sitemap.xml", *links})
        for path, contents in old.items():
            if path not in {"about.html", "sitemap.xml"}:
                current = (SITE / path).read_bytes()
                if path in links:
                    candidate = new[path]
                    for block in links[path]:
                        self.assertEqual(candidate.count(block), 1)
                        candidate = candidate.replace(block, b"")
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                    self.assertEqual(candidate, contents)
                self.assertEqual(contents, current, path)
        old_urls = [node.text for node in XML.fromstring(old["sitemap.xml"]).findall(".//{*}loc")]
        new_urls = [node.text for node in XML.fromstring(new["sitemap.xml"]).findall(".//{*}loc")]
        self.assertCountEqual(new_urls, old_urls + [f"{ORIGIN}/{path}" for path in self.routes])
        self.assertEqual((len(old_urls), len(new_urls)), (185, 195))
        for family in self.families:
            state = report[family["id"]]
            self.assertTrue(state["emitted"] and state["evidence_eligible"])
            self.assertFalse(state["release_approved"])
            for locale, page in family["locales"].items():
                file = page["route"][1:]
                review = (preview / file).read_text()
                html = (target / file).read_text()
                self.assertIn("noindex,follow", review)
                self.assertNotIn('rel="canonical"', review)
                self.assertNotIn(file, (preview / "sitemap.xml").read_text())
                self.assertIn(f'rel="canonical" href="{ORIGIN}/{file}"', html)
                self.assertIn(f'<html lang="{locale}">', html)
                for lang, equivalent in family["locales"].items():
                    self.assertIn(f'hreflang="{lang}" href="{ORIGIN}{equivalent["route"]}"', html)

    def test_crawlable_categories_and_inclusive_overlaps(self):
        output, _ = self.generate("preview", preview=True)
        html = (output / NICE).read_text()
        for group in winter.GROUPS:
            self.assertIn(f'href="#winter-{group}"', html)
            self.assertIn(f'id="winter-{group}" tabindex="-1"', html)
        _, events, _ = winter.read(self.raw)
        actual = [(start.isoformat(), end.isoformat(), a, b) for start, end, a, b in winter.overlap(events, AS_OF)]
        self.assertEqual(actual, [
            ("2027-02-10", "2027-02-14", "Nice", "Mandelieu-La Napoule"),
            ("2027-02-13", "2027-02-14", "Menton", "Mandelieu-La Napoule"),
            ("2027-02-13", "2027-02-28", "Nice", "Menton"),
        ])
        self.assertIn("Individual sessions may differ", html)
        self.assertIn('href="/tools/itinerary.html"', html)
        self.assertIn('href="https://www.sncf-connect.com/train/horaires/antibes/nice"', html)

    def test_actual_ticket_scope_and_independent_ticket_expiry(self):
        output, _ = self.generate("fresh", preview=True)
        menton = (output / MENTON).read_text()
        self.assertIn("Grandstand seats", menton)
        self.assertNotIn("Organizer lists this option as sold out", menton)
        self.assertNotIn("Free village entry", menton)
        self.assertIn('datetime="2027-02-21"', menton)
        html = (output / NICE).read_text()
        self.assertIn("Free with a reservation", html)
        self.assertIn("Opening announced", html)
        self.raw["sources"]["nice-rules"]["expires_on"] = "2026-12-14"
        self.raw["sources"]["nice-rules"]["reviewed_on"] = "2026-12-13"
        revised, _ = self.generate("stale-booking", preview=True)
        fresh, stale = tree(output), tree(revised)
        self.assertEqual({key for key in fresh if fresh[key] != stale[key]}, {NICE, "fr/guides/carnaval-nice-depuis-antibes.html"})
        self.assertIn("Ticket status needs rechecking", stale[NICE].decode())
        self.assertIn('datetime="2027-02-17"', stale[NICE].decode())

    def test_expired_transport_keeps_preview_and_holds_only_affected_pair(self):
        self.raw["sources"]["mimosa-rail"].update(reviewed_on="2026-12-01", expires_on="2026-12-14")
        target, report = self.generate("hold")
        self.assertTrue(report["nice-carnival"]["emitted"])
        self.assertFalse(report["mandelieu-mimosa-festival"]["emitted"])
        self.assertNotIn("mandelieu-mimosa-festival", (target / NICE).read_text())
        review, _ = self.generate("preview", preview=True)
        self.assertIn("return", (review / "guides/mandelieu-mimosa-festival.html").read_text())

    def test_cancelled_stale_and_ended_withdraw_dates(self):
        self.raw["events"][1]["editions"][0]["status"] = "cancelled"
        target, _ = self.generate("cancelled", preview=True)
        self.assertIn("Edition cancelled", (target / MENTON).read_text())
        self.assertNotIn('datetime="2027-02-13"', (target / MENTON).read_text())
        self.assertNotIn("Nice · Menton ·", (target / NICE).read_text())
        review, _ = self.generate("stale", as_of=date(2026, 12, 30), preview=True)
        self.assertIn("Dates need to be rechecked", (review / NICE).read_text())
        stale, _ = self.generate("stale-candidate", as_of=date(2026, 12, 30))
        self.assertTrue(self.routes.isdisjoint(tree(stale)))
        ended, _ = self.generate("ended", as_of=date(2027, 3, 8), preview=True)
        self.assertIn("Edition ended", (ended / "guides/violet-festival-tourrettes.html").read_text())

    def test_replay_and_source_correction_are_scoped(self):
        first, _ = self.generate("one", preview=True)
        second, _ = self.generate("two", preview=True)
        self.assertEqual(tree(first), tree(second))
        self.raw["events"][2]["editions"][0]["parts"][0]["end"] = "2027-02-15"
        revised, _ = self.generate("changed", preview=True)
        before, after = tree(first), tree(revised)
        self.assertEqual({key for key in before if before[key] != after[key]}, {
            NICE, "fr/guides/carnaval-nice-depuis-antibes.html",
            "guides/mandelieu-mimosa-festival.html", "fr/guides/fete-mimosa-mandelieu.html",
        })
        self.assertIn('datetime="2027-02-15"', after[NICE].decode())

    def test_live_release_uses_review_window_and_keeps_canonicals(self):
        for day, expected in ((date(2026, 12, 16), True), (date(2026, 12, 30), False)):
            target = self.root / str(day)
            report = build(target, self.manifest, eligible_data(day), release_requested=True, render_pages=True)
            self.assertTrue(report["nice-carnival"]["release_approved"])
            self.assertEqual(report["nice-carnival"]["evidence_eligible"], expected)
            self.assertTrue(all((target / path).is_file() for path in self.routes))
            html = (target / NICE).read_text()
            self.assertEqual('datetime="2027-02-09"' in html, expected)
            self.assertIn('rel="canonical"', html)
            self.assertIn('#enquiry', html)
            self.assertNotIn('{% if winter_day', html)
        self.manifest["winter_release"]["routes"]["nice-carnival"]["en"] = "/guides/other.html"
        with self.assertRaisesRegex(ValueError, "approved pairs"):
            build(self.root / "invalid", self.manifest, eligible_data(AS_OF), release_requested=True)

    def test_seasonal_switches_cannot_be_combined(self):
        with self.assertRaisesRegex(ValueError, "one seasonal cohort"):
            build(self.root / "both", self.manifest, eligible_data(AS_OF), preview=True,
                  winter_candidate=True, festive_candidate=True)
