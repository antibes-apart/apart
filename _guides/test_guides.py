from copy import deepcopy
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML
from zipfile import ZipFile

from build import DATA, ORIGIN, ROOT, SITE, base_files, baseline_content, build, eligible_data, read_json, site_manifest, validate_manifest
from beaches import beach_records, read_workbook_projection, validate_archive

AS_OF = date(2026, 12, 14)
EN = "guides/antibes-public-beach-facilities.html"
FR = "fr/guides/plages-publiques-antibes-equipements.html"
CULTURE = "guides/antibes-museum-and-libraries.html"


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
        expected = {name: baseline_content(name) for name in base_files()}
        for release in (False, True):
            target = self.output / str(release)
            manifest = deepcopy(self.manifest)
            if release:
                manifest["families"][0]["approval"]["index_release"] = False
            report = build(target, manifest, self.data, release_requested=release)
            self.assertEqual(tree(target), expected)
            self.assertFalse(any(family["emitted"] for family in report.values()))

    def test_preview_has_only_two_noindex_pages_and_dated_field_meanings(self):
        target = self.output / "preview"
        run = build(target, self.manifest, self.data, preview=True)
        self.assertEqual(run["public-beach-comparison"]["records"], 18)
        self.assertEqual(run["public-beach-comparison"]["groups"], 2)
        self.assertFalse((target / CULTURE).exists())
        self.assertEqual({name for name in tree(target) if "/guides/" in "/" + name}, {EN, FR})
        self.assertEqual((target / "sitemap.xml").read_bytes(), baseline_content("sitemap.xml"))
        self.assertEqual((target / "scripts/enquiry.js").read_bytes(), (SITE / "scripts/enquiry.js").read_bytes())
        for name, locale, locale_link, opposite, blank, caveat in [
            (EN, "en", "/contact.html#enquiry", FR, "Unreported", "does not guarantee access"),
            (FR, "fr", "/contact.html?lang=fr#enquiry", EN, "Non renseigné", "ne garantit ni l’accès"),
        ]:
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
                for item in ("Antibes (7)", "Juan-les-Pins (11)", "PLAGE DE LA SALIS 1", "PLAGE DE LA SALIS 2",
                             "PLAGE LUTETIA", "SECTEUR LUTETIA", "WC chimique", blank, caveat):
                    self.assertIn(item, html)
                self.assertEqual(html.count("Source : Ville d’Antibes, disponible sur data.gouv.fr, "
                                            "mise à jour du 29 juillet 2026"), 1)
                for item in ("garesetconnexions", "sncf.com", "gtag", "cookies.js", "seasonal rates"):
                    self.assertNotIn(item, html)

    def test_release_needs_two_approvals_and_command_flag_and_emits_reciprocal_urls(self):
        family = self.manifest["families"][0]
        family["locales"]["en"]["aliases"] = ["/guides/antibes-beach-comparison.html"]
        family["approval"] = {"content_reviewed": True, "index_release": False}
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
        alias = (target / "guides/antibes-beach-comparison.html").read_text()
        self.assertIn(f'canonical" href="{ORIGIN}/{EN}"', alias)
        sitemap = XML.parse(target / "sitemap.xml")
        existing = {n.text for n in XML.fromstring(baseline_content("sitemap.xml")).findall(".//{*}loc")}
        self.assertEqual({n.text for n in sitemap.findall(".//{*}loc")}, existing | {ORIGIN + "/" + EN, ORIGIN + "/" + FR})
        self.assertIn(f'href="/{EN}"', (target / "about.html").read_text())

    def test_checked_in_release_is_reproducible_with_the_garoupe_note(self):
        target = self.output / "release"
        build(target, site_manifest(), self.data, release_requested=True)
        for path in ("index.html", "about.html", "sitemap.xml", EN, FR):
            self.assertEqual((target / path).read_bytes(), (SITE / path).read_bytes())
        for path, sector_sentence in [(EN, "under Juan-les-Pins"), (FR, "dans le secteur Juan-les-Pins")]:
            html = (target / path).read_text()
            group = html.split('id="comparison-group-2"', 1)[1]
            self.assertIn("PLAGE DE LA GAROUPE", group)
            self.assertIn("Cap d’Antibes", group)
            self.assertIn(sector_sentence, group)
            self.assertIn("le-stationnement-ameliore-a-la-garoupe", group)

    def test_rejects_collisions_duplicates_locale_gaps_and_unreviewed_routes(self):
        mutations = [
            lambda m: m["families"][0]["locales"]["en"].update(route="/contact.html"),
            lambda m: m["families"][0]["locales"]["en"].update(aliases=["/" + EN]),
            lambda m: m["families"][1].update(intent=m["families"][0]["intent"]),
            lambda m: m["families"][0]["locales"].pop("fr"),
            lambda m: m["families"][0]["locales"]["fr"].update(route="/guides/english.html"),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                sample = deepcopy(self.manifest)
                sample["families"].extend(read_json(ROOT / "fixtures/culture-family.json")["families"])
                mutate(sample)
                with self.assertRaises(ValueError):
                    validate_manifest(sample)

    def test_replay_and_incremental_eligible_record_change_only_the_two_family_pages(self):
        first, replay, second = (self.output / name for name in ("first", "replay", "second"))
        build(first, self.manifest, self.data, preview=True)
        build(replay, self.manifest, self.data, preview=True)
        self.assertEqual(tree(first), tree(replay))
        extra = {"id": "place:antibes-beaches:fixture-public", "source": "antibes-beaches",
                 "observed_on": "2026-12-14", "updated_on": "2026-07-29", "confidence": "high",
                 "fields": {"name.fr": "Plage de test", "category": "beach", "sector": "Antibes",
                            "area": "area:insee:06004", "toilet_type": "chemical", "shower_count": 2}}
        build(second, self.manifest, eligible_data(AS_OF, [extra]), preview=True)
        before, after = tree(first), tree(second)
        self.assertEqual(set(before), set(after))
        self.assertEqual({name for name in before if before[name] != after[name]}, {EN, FR})
        for name in (EN, FR):
            self.assertIn("Plage de test", after[name].decode())
            self.assertIn("Antibes (8)", after[name].decode())

    def test_missing_stale_and_ineligible_evidence_cannot_force_a_release(self):
        self.manifest["families"][0]["approval"] = {"content_reviewed": True, "index_release": True}
        missing = self.output / "missing"
        build(missing, self.manifest, eligible_data(AS_OF, include_beaches=False), preview=True)
        self.assertFalse((missing / EN).exists())
        self.data["as_of"] = "2027-07-01"
        stale = self.output / "stale"
        build(stale, self.manifest, self.data, release_requested=True)
        self.assertFalse((stale / EN).exists())
        self.data["view"] = "reference"
        with self.assertRaises(ValueError):
            build(self.output / "reference", self.manifest, self.data, preview=True)

    def test_culture_fixture_still_exercises_the_reusable_comparison_renderer(self):
        target = self.output / "culture-fixture"
        build(target, read_json(ROOT / "fixtures/culture-family.json"), self.data, preview=True)
        culture = (target / CULTURE).read_text()
        for name in ("Musée Picasso", "Médiathèque Albert Camus", "Médiathèque des Semboules"):
            self.assertIn(name, culture)
        self.assertFalse((target / EN).exists())


class WorkbookTests(unittest.TestCase):
    def test_reviewed_projection_preserves_rows_source_semantics_and_named_sections(self):
        projection = read_json(DATA / "beaches-public.json")
        self.assertEqual(projection["rows"][4]["publicStatus"], "plage publique ")
        self.assertEqual(projection["rows"][-1]["name"], "PLAGE DE LA SIESTA ")
        records = beach_records(projection)
        self.assertEqual(len(records), 18)
        self.assertEqual(len({item["id"] for item in records}), 18)
        self.assertTrue(all(item["updated_on"] == "2026-07-29" for item in records))
        by_name = {item["fields"]["name.fr"]: item["fields"] for item in records}
        self.assertNotIn("toilet_type", by_name["PLAGE DE LA FONTONNE"])
        self.assertEqual(by_name["PLAGE DU FORT CARRE"]["toilet_type"], "chemical")
        self.assertEqual(by_name["PLAGE DE LA GRAVETTE"]["toilet_type"], "listed")
        self.assertEqual(by_name["SECTEUR LUTETIA"]["shower_count"], 9)
        self.assertTrue(by_name["PLAGE DU PONTEIL"]["access_listed"])
        self.assertNotIn("access_listed", by_name["PLAGE DE LA SALIS 2"])
        for key, value in (("publicStatus", "concession"), ("showers", "inconnu"), ("toilets", "autre")):
            with self.subTest(key=key):
                invalid = deepcopy(projection)
                invalid["rows"][0][key] = value
                with self.assertRaises(ValueError):
                    beach_records(invalid)
        invalid = deepcopy(projection)
        invalid["rows"][0]["price"] = "10"
        with self.assertRaises(ValueError):
            beach_records(invalid)

    def test_xlsx_column_projection_preserves_original_strings_and_omits_nonpublic_rows(self):
        from openpyxl import Workbook

        def book(showers=2):
            stream = BytesIO()
            workbook = Workbook()
            sheet = workbook.active
            for column in "CDILMOP":
                sheet[f"{column}1"] = f"Header {column}"
            for cell, value in {"C2": "Fixture Public ", "D2": "plage publique ", "I2": "Antibes",
                                "L2": "oui", "O2": showers, "Q2": "Excluded field",
                                "C3": "Fixture Conceded", "D3": "plage concédée", "I3": "Antibes",
                                "O3": 4, "P3": "oui"}.items():
                sheet[cell] = value
            workbook.save(stream)
            workbook.close()
            return stream.getvalue()

        contents = book()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            read_workbook_projection(contents)
        named, rows = read_workbook_projection(contents, expected_hash=sha256(contents).hexdigest())
        self.assertEqual(named, 2)
        self.assertEqual(rows, [{"name": "Fixture Public ", "publicStatus": "plage publique ",
                                 "sector": "Antibes", "access": "oui", "label": None,
                                 "showers": "2", "toilets": None}])
        formula = book("=1+1")
        with self.assertRaisesRegex(ValueError, "formula"):
            read_workbook_projection(formula, expected_hash=sha256(formula).hexdigest())
        xml = BytesIO()
        with ZipFile(xml, "w") as archive:
            archive.writestr("workbook.xml", '<!DOCTYPE x [<!ENTITY demo "blocked">]><x/>')
        with self.assertRaisesRegex(ValueError, "DTD"):
            validate_archive(xml.getvalue())


if __name__ == "__main__":
    unittest.main()
