from copy import deepcopy
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML
from zipfile import ZipFile

from build import ORIGIN, ROOT, SITE, base_files, build, eligible_data, read_json, validate_manifest
from beaches import validate_archive, workbook_rows

AS_OF = date(2026, 12, 14)
EN = "guides/antibes-museum-and-libraries.html"
FR = "fr/guides/musee-et-mediatheques-antibes.html"
BEACH = "guides/antibes-public-beach-facilities.html"


def tree(path):
    return {file.relative_to(path).as_posix(): file.read_bytes()
            for file in path.rglob("*") if file.is_file()}


class GuidesTests(unittest.TestCase):
    def setUp(self):
        self.manifest = read_json(ROOT / "families.json")
        self.data = eligible_data(AS_OF)
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)

    def test_default_and_unapproved_release_are_byte_for_byte_the_live_site(self):
        expected = {name: (SITE / name).read_bytes() for name in base_files()}
        for release in (False, True):
            target = self.output / str(release)
            report = build(target, self.manifest, self.data, release_requested=release)
            self.assertEqual(tree(target), expected)
            self.assertFalse(any(family["emitted"] for family in report.values()))

    def test_preview_has_no_index_signals_or_reference_transport(self):
        target = self.output / "preview"
        run = build(target, self.manifest, self.data, preview=True)
        self.assertEqual(run["culture-visit-comparison"]["records"], 3)
        self.assertFalse(run["public-beach-comparison"]["emitted"])
        self.assertFalse((target / BEACH).exists())
        self.assertEqual((target / "sitemap.xml").read_bytes(), (SITE / "sitemap.xml").read_bytes())
        self.assertEqual((target / "scripts/enquiry.js").read_bytes(), (SITE / "scripts/enquiry.js").read_bytes())
        for name, locale, locale_link, opposite in [(EN, "en", "/contact.html#enquiry", FR),
                                                   (FR, "fr", "/contact.html?lang=fr#enquiry", EN)]:
            with self.subTest(locale=locale):
                html = (target / name).read_text()
                self.assertIn(f'<html lang="{locale}">', html)
                self.assertIn('content="noindex,follow"', html)
                self.assertNotIn('rel="canonical"', html)
                self.assertNotIn("hreflang=", html)
                self.assertIn(f'href="/{opposite}"', html)
                self.assertIn(f'href="{locale_link}"', html)
                self.assertIn('href="/about.html', html)
                self.assertIn(f'href="/{name}"', (target / "about.html").read_text())
                for item in ("Musée Picasso", "Place Mariejol", "Médiathèque Albert Camus", "Médiathèque des Semboules"):
                    self.assertIn(item, html)
                for item in ("garesetconnexions", "sncf.com", "gtag", "cookies.js"):
                    self.assertNotIn(item, html)

    def test_release_needs_two_approvals_and_command_flag_and_emits_reciprocal_urls(self):
        family = self.manifest["families"][1]
        family["locales"]["en"]["aliases"] = ["/guides/antibes-culture.html"]
        family["approval"]["content_reviewed"] = True
        build(self.output / "content-only", self.manifest, self.data, release_requested=True)
        self.assertFalse((self.output / "content-only" / EN).exists())
        family["approval"]["index_release"] = True
        build(self.output / "no-command", self.manifest, self.data)
        self.assertFalse((self.output / "no-command" / EN).exists())
        target = self.output / "released"
        build(target, self.manifest, self.data, release_requested=True)
        for name in (EN, FR):
            html = (target / name).read_text()
            self.assertNotIn("noindex", html)
            self.assertIn(f'<link rel="canonical" href="{ORIGIN}/{name}">', html)
            for locale, opposite in (("en", EN), ("fr", FR)):
                self.assertIn(f'hreflang="{locale}" href="{ORIGIN}/{opposite}"', html)
        alias = (target / "guides/antibes-culture.html").read_text()
        self.assertIn(f'canonical" href="{ORIGIN}/{EN}"', alias)
        sitemap = XML.parse(target / "sitemap.xml")
        urls = {n.text for n in sitemap.findall(".//{*}loc")}
        self.assertEqual(urls, {ORIGIN + "/" + name for name in ("", "about.html", "contact.html", EN, FR)})
        self.assertIn(f'href="/{EN}"', (target / "about.html").read_text())
        self.assertFalse((target / BEACH).exists())

    def test_rejects_collisions_duplicates_locale_gaps_and_unreviewed_routes(self):
        mutations = [
            lambda m: m["families"][1]["locales"]["en"].update(route="/contact.html"),
            lambda m: m["families"][1]["locales"]["en"].update(aliases=["/guides/antibes-museum-and-libraries.html"]),
            lambda m: m["families"][1].update(intent=m["families"][0]["intent"]),
            lambda m: m["families"][1]["locales"].pop("fr"),
            lambda m: m["families"][1]["locales"]["fr"].update(route="/guides/english.html"),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                sample = deepcopy(self.manifest)
                mutate(sample)
                with self.assertRaises(ValueError):
                    validate_manifest(sample)

    def test_replay_and_incremental_eligible_record_change_only_the_two_family_pages(self):
        first = self.output / "first"
        replay = self.output / "replay"
        second = self.output / "second"
        build(first, self.manifest, self.data, preview=True)
        build(replay, self.manifest, self.data, preview=True)
        self.assertEqual(tree(first), tree(replay))
        extra = {"id": "amenity:apart:fixture-library", "source": "antibes-libraries",
                 "observed_on": "2026-12-14", "updated_on": "2022-07-13", "confidence": "high",
                 "fields": {"name.fr": "Médiathèque de test", "category": "library", "area": "area:insee:06004"}}
        build(second, self.manifest, eligible_data(AS_OF, [extra]), preview=True)
        before, after = tree(first), tree(second)
        self.assertEqual(set(before), set(after))
        self.assertEqual({name for name in before if before[name] != after[name]}, {EN, FR})
        for name in (EN, FR):
            self.assertIn("Médiathèque de test", after[name].decode())

    def test_stale_and_ineligible_evidence_cannot_force_a_release(self):
        for family in self.manifest["families"]:
            family["approval"] = {"content_reviewed": True, "index_release": True}
        self.data["as_of"] = "2027-07-01"
        target = self.output / "stale"
        build(target, self.manifest, self.data, release_requested=True)
        self.assertFalse((target / EN).exists())
        self.data["view"] = "reference"
        with self.assertRaises(ValueError):
            build(self.output / "reference", self.manifest, self.data, preview=True)


class WorkbookTests(unittest.TestCase):
    def test_xlsx_allowlist_blank_no_and_unsafe_workbooks(self):
        from openpyxl import Workbook

        def book(cell=""):
            stream = BytesIO()
            workbook = Workbook()
            sheet = workbook.active
            sheet.append(["Name", "Sector", "Management", "WC", "Shower", "Patrol"])
            sheet.append(["Fixture Public", "Centre", "Public", cell, "No", "Summer"])
            sheet.append(["Fixture Private", "Centre", "Private", "Yes", "Yes", "Summer"])
            workbook.save(stream)
            return stream.getvalue()

        mapping = {"sheet": "Sheet", "header_row": 1, "public_values": ["Public"],
                   "columns": {"name.fr": "Name", "sector": "Sector", "management": "Management",
                               "toilets": "WC", "showers": "Shower"},
                   "facility_values": {"present": ["Yes"], "absent": ["No"]},
                   "ids": {"Centre": {"Fixture Public": "fixture-public"}}}
        contents = book()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            workbook_rows(contents, mapping)
        rows = workbook_rows(contents, mapping, expected_hash=sha256(contents).hexdigest(), expected_rows=2)
        self.assertEqual(len(rows), 1)
        fields = rows[0]["fields"]
        self.assertNotIn("toilets", fields)
        self.assertFalse(fields["showers"])
        self.assertNotIn("Patrol", repr(rows))
        for cell in ("=1+1", "Unknown token"):
            malformed = book(cell)
            with self.assertRaises(ValueError):
                workbook_rows(malformed, mapping, expected_hash=sha256(malformed).hexdigest(), expected_rows=2)
        xml = BytesIO()
        with ZipFile(xml, "w") as archive:
            archive.writestr("workbook.xml", '<!DOCTYPE x [<!ENTITY demo "blocked">]><x/>')
        with self.assertRaisesRegex(ValueError, "DTD"):
            validate_archive(xml.getvalue())

    def test_generated_beach_comparison_when_reviewed_fields_exist(self):
        fixture = []
        for group in ("Centre", "Ouest"):
            for index in (1, 2):
                key = f"{group.lower()}-{index}"
                fields = {"name.fr": f"Plage de test {key}", "sector": group,
                          "area": "area:insee:06004", "category": "beach",
                          "showers": index == 1}
                if index == 1:
                    fields["toilets"] = True
                fixture.append({"id": f"place:antibes-beaches:{key}", "source": "antibes-beaches",
                                "observed_on": "2026-12-14", "updated_on": "2026-07-29",
                                "confidence": "high", "fields": fields})
        with TemporaryDirectory() as temp:
            output = Path(temp) / "test"
            build(output, read_json(ROOT / "families.json"), eligible_data(AS_OF, fixture), preview=True)
            page = (output / BEACH).read_text()
            for label in ("Not documented", "Recorded as absent", "29 juillet 2026", "guides/antibes-museum-and-libraries.html"):
                self.assertIn(label, page)


if __name__ == "__main__":
    unittest.main()
