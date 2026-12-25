from copy import deepcopy
from datetime import date
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as XML

import festive
from build import ORIGIN, SITE, build, eligible_data, site_manifest
from test_guides import tree

AS_OF = date(2026, 12, 15)


class FestiveTests(unittest.TestCase):
    def setUp(self):
        self.manifest = site_manifest()
        self.raw = self.manifest["festive"]
        self.routes = {entry["route"][1:] for family in festive.families(self.raw)
                       for entry in family["locales"].values()}
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def generate(self, name, *, as_of=AS_OF, preview=False):
        target = self.root / name
        report = build(target, self.manifest, eligible_data(as_of), preview=preview,
                       release_requested=not preview, festive_candidate=True)
        return target, report

    def test_preview_and_release_simulation_reconcile_exact_urls(self):
        root, preview = self.generate("preview", preview=True)
        candidate, preview_release = self.generate("candidate")
        baseline = self.root / "ordinary"
        unapproved = deepcopy(self.manifest)
        unapproved.pop("travel_release", None)
        unapproved.pop("festive_release")
        unapproved.pop("cannes_release", None)
        unapproved.pop("annual_release", None)
        unapproved.pop("winter_release", None)
        build(baseline, unapproved, eligible_data(AS_OF), release_requested=True)
        old, new = tree(baseline), tree(candidate)
        self.assertEqual(set(new) - set(old), self.routes)
        self.assertEqual(len(self.routes), 10)
        self.assertEqual({key for key in old if old[key] != new[key]}, {"about.html", "sitemap.xml"})
        for path in self.routes:
            html = (root / path).read_text()
            self.assertIn("noindex,follow", html)
            self.assertNotIn('rel="canonical"', html)
            self.assertNotIn(path, (root / "sitemap.xml").read_text())
            self.assertNotIn(b"noindex", new[path])
            self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"'.encode(), new[path])
        for family in festive.families(self.raw):
            key = family["id"]
            self.assertTrue(preview[key]["emitted"] and preview_release[key]["evidence_eligible"])
            self.assertFalse(preview_release[key]["release_approved"])
            for locale, page in family["locales"].items():
                html = (candidate / page["route"][1:]).read_text()
                self.assertIn(f'<html lang="{locale}">', html)
                for alt, equivalent in family["locales"].items():
                    self.assertIn(f'hreflang="{alt}" href="{ORIGIN}{equivalent["route"]}"', html)
        existing = [node.text for node in XML.fromstring(old["sitemap.xml"]).findall(".//{*}loc")]
        released = [node.text for node in XML.fromstring(new["sitemap.xml"]).findall(".//{*}loc")]
        self.assertCountEqual(released, existing + [f"{ORIGIN}/{path}" for path in self.routes])
        self.assertEqual((len(existing), len(released)), (15, 25))
        # The earlier partial release has no island guide. Remove only the
        # exact localized TER link to that later owner, never arbitrary markup.
        from travel_guides import RELATED
        island = self.manifest["travel_guides"]["guides"]["lerins"]
        for file, data in old.items():
            if file not in {"about.html", "sitemap.xml"}:
                from re import sub
                current = sub(rb'<section class="(?:stay-planning|transport-resolution|beach-planning)">.*?</section>', b"", (SITE / file).read_bytes())
                # The public facilities comparison acquired a dated beach advisory
                # after this historical release. Its module is removed above; only
                # these two routes need the corresponding Pages front matter stripped.
                from verify_beach_supervision_export import PATHS,PREFIX
                if file in PATHS:
                    self.assertTrue(current.startswith(PREFIX))
                    current=current[len(PREFIX):]
                for lang, (route, _) in RELATED["rail"].items():
                    if file == route[1:]:
                        target = island["locales"][lang]["route"]
                        label = escape(island["links_from"]["riviera-ter-day-trips"][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                        # This historical release has neither the later island nor week owner.
                        from post_research_links import render_link
                        entry = next(item for item in self.manifest["post_research_links"]["links"]
                                     if item["source"] == "riviera-ter-day-trips")
                        week = next(item for item in self.manifest["stay_itineraries"]["plans"]
                                    if item["id"] == entry["target"])
                        block = render_link(entry, lang, week["locales"][lang]["route"]).encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # This same historical release also predates the regional ticket owner.
                ticket = self.manifest["travel_guides"]["guides"]["riviera-transport-pass"]
                for owner, labels in ticket["links_from"].items():
                    source = next(f for f in self.manifest["families"] if f["id"] == owner)
                    for lang, page in source["locales"].items():
                        if file != page["route"][1:]:
                            continue
                        target = ticket["locales"][lang]["route"]
                        label = escape(labels[lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # This old release also predates the Ventimiglia rail-trip owner.
                trip = self.manifest["travel_guides"]["guides"]["ventimiglia-day-trip"]
                for lang, (route, _) in RELATED["rail"].items():
                    if file == route[1:]:
                        target = trip["locales"][lang]["route"]
                        label = escape(trip["links_from"]["riviera-ter-day-trips"][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # The historical festive release likewise predates the central Nice walk owner.
                city = self.manifest["travel_guides"]["guides"]["nice-old-town-castle-hill"]
                for lang, (route, _) in RELATED["rail"].items():
                    if file == route[1:]:
                        target = city["locales"][lang]["route"]
                        label = escape(city["links_from"]["riviera-ter-day-trips"][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # The historical festive release also predates the regional family science owner.
                family = self.manifest["travel_guides"]["guides"]["riviera-family-nature-science"]
                for lang, (route, _) in RELATED["rail"].items():
                    if file == route[1:]:
                        target = family["locales"][lang]["route"]
                        label = escape(family["links_from"]["riviera-ter-day-trips"][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # The historical festive release likewise predates the inland rail decision.
                inland = self.manifest["travel_guides"]["guides"]["riviera-inland-rail-choice"]
                for lang, (route, _) in RELATED["rail"].items():
                    if file == route[1:]:
                        target = inland["locales"][lang]["route"]
                        label = escape(inland["links_from"]["riviera-ter-day-trips"][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # Earlier festive output has neither the later luggage owner nor its exact contextual links.
                luggage = self.manifest["travel_guides"]["guides"]["riviera-luggage-storage"]
                for owner in ("nice-airport-antibes-train","antibes-car-free"):
                    family = next(f for f in self.manifest["families"] if f["id"]==owner)
                    for lang, page in family["locales"].items():
                        if file != page["route"][1:]:
                            continue
                        target = luggage["locales"][lang]["route"]
                        label = escape(luggage["links_from"][owner][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # Earlier festive output has neither the later cycling owner nor its exact contextual links.
                cycle = self.manifest["travel_guides"]["guides"]["riviera-coastal-cycle-rail"]
                for owner in ("riviera-ter-day-trips","antibes-car-free"):
                    family = next(f for f in self.manifest["families"] if f["id"]==owner)
                    for lang, page in family["locales"].items():
                        if file != page["route"][1:]:
                            continue
                        target = cycle["locales"][lang]["route"]
                        label = escape(cycle["links_from"][owner][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # Earlier festive output has no later Saint-Tropez rail owner link.
                tropez = self.manifest["travel_guides"]["guides"]["saint-tropez-without-car"]
                family = next(f for f in self.manifest["families"] if f["id"]=="riviera-ter-day-trips")
                for lang, page in family["locales"].items():
                    if file != page["route"][1:]:
                        continue
                    target = tropez["locales"][lang]["route"]
                    label = escape(tropez["links_from"]["riviera-ter-day-trips"][lang])
                    block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                    self.assertEqual(current.count(block), 1)
                    current = current.replace(block, b"")
                # This old release also predates the public-beaches-by-rail owner.
                beach_rail = self.manifest["travel_guides"]["guides"]["riviera-public-beaches-by-train"]
                for owner in ("riviera-ter-day-trips", "public-beach-comparison"):
                    family = next(f for f in self.manifest["families"] if f["id"] == owner)
                    for lang, page in family["locales"].items():
                        if file != page["route"][1:]:
                            continue
                        target = beach_rail["locales"][lang]["route"]
                        label = escape(beach_rail["links_from"][owner][lang])
                        block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                        self.assertEqual(current.count(block), 1)
                        current = current.replace(block, b"")
                # The earlier festive release also predates the local map owner.
                orientation = self.manifest["travel_guides"]["guides"]["antibes-map-orientation"]
                owner = "antibes-car-free"
                family = next(f for f in self.manifest["families"] if f["id"] == owner)
                for lang, page in family["locales"].items():
                    if file != page["route"][1:]:
                        continue
                    target = orientation["locales"][lang]["route"]
                    label = escape(orientation["links_from"][owner][lang])
                    block = f'<p class="trip-option"><a href="{target}">{label}</a></p>'.encode()
                    self.assertEqual(current.count(block), 1)
                    current = current.replace(block, b"")
                self.assertEqual(data, current, file)

    def test_scope_and_dates(self):
        target, _ = self.generate("scope", preview=True)
        antibes = (target / "guides/antibes-christmas-market.html").read_text()
        self.assertIn('datetime="2026-12-05"', antibes)
        self.assertIn('datetime="2026-12-19"', antibes)
        self.assertIn("Pinède Gould", antibes)
        nice = (target / "guides/nice-christmas-market.html").read_text()
        self.assertIn('datetime="2026-11-26"', nice)
        self.assertNotIn('datetime="2026-11-25"', nice)
        cannes = (target / "guides/cannes-christmas-market.html").read_text()
        self.assertIn('datetime="2026-11-28"', cannes)
        self.assertNotIn('datetime="2026-11-27"', cannes)
        hub = (target / "guides/riviera-christmas-markets.html").read_text()
        for city in ("Menton", "Grasse", "Cagnes-sur-Mer"):
            self.assertIn(city, hub)
        self.assertIn("Town programme · Town festivities", hub)
        self.assertNotIn('datetime="2026-12-11"', hub)

    def test_source_correction_replays_and_fans_out_only_to_hub_and_pair(self):
        before, _ = self.generate("before", preview=True)
        replay, _ = self.generate("replay", preview=True)
        self.assertEqual(tree(before), tree(replay))
        record = next(value for value in self.raw["events"] if value["city"] == "Monaco")
        record["editions"][0]["parts"][0]["end"] = "2027-01-02"
        after, _ = self.generate("corrected", preview=True)
        old, new = tree(before), tree(after)
        self.assertEqual({key for key in old if old[key] != new[key]}, {
            "guides/riviera-christmas-markets.html", "fr/guides/marches-noel-cote-azur-en-train.html",
            "guides/monaco-christmas-village.html", "fr/guides/village-noel-monaco-depuis-antibes.html",
        })
        for local in record["locales"].values():
            self.assertIn(b'datetime="2027-01-02"', new[local["route"][1:]])

    def test_cancelled_edition_fails_closed_in_both_modes(self):
        event = next(value for value in self.raw["events"] if value["city"] == "Monaco")
        event["editions"][0]["status"] = "cancelled"
        target, _ = self.generate("cancelled", preview=True)
        for path in ("guides/monaco-christmas-village.html", "fr/guides/village-noel-monaco-depuis-antibes.html"):
            body = (target / path).read_text()
            self.assertIn("annulée" if path.startswith("fr") else "cancelled", body)
            self.assertNotIn('datetime="2026-12-04"', body)
        candidate, report = self.generate("cancelled-candidate")
        self.assertFalse(report[event["id"]]["emitted"])
        self.assertFalse((candidate / "guides/monaco-christmas-village.html").exists())
        self.assertNotIn("monaco-christmas-village", (candidate / "sitemap.xml").read_text())

    def test_stale_and_ended_editions_lose_dated_claims_and_candidate_urls(self):
        for name, when, text in (("stale", date(2026, 12, 23), "Dates need to be rechecked"),
                                  ("ended", date(2027, 1, 4), "Edition ended")):
            with self.subTest(name=name):
                review, _ = self.generate(name, as_of=when, preview=True)
                body = (review / ("guides/nice-christmas-market.html" if name == "stale" else "guides/antibes-christmas-market.html")).read_text()
                self.assertIn(text, body)
                self.assertNotIn('datetime="2026-11-26"' if name == "stale" else 'datetime="2026-12-05"', body)
                candidate, _ = self.generate(name + "-candidate", as_of=when)
                self.assertTrue(self.routes.isdisjoint(tree(candidate)))

    def test_unannounced_and_bad_source(self):
        event = self.raw["events"][0]
        event["editions"].append({"year": 2027, "status": "unannounced", "parts": []})
        target, _ = self.generate("unannounced", preview=True)
        body = (target / "guides/antibes-christmas-market.html").read_text()
        self.assertIn("Dates unconfirmed", body)
        self.assertNotIn('datetime="2026-12-05"', body)
        self.raw["sources"]["antibes"]["url"] = "https://example.org/noel"
        with self.assertRaisesRegex(ValueError, "Unofficial event source"):
            self.generate("bad", preview=True)


    def test_approved_routes_are_durable_and_withdraw_claims(self):
        actual = self.root / "source"
        report = build(actual, self.manifest, eligible_data(AS_OF), release_requested=True)
        for family in festive.families(self.raw):
            self.assertTrue(report[family["id"]]["release_approved"])
        for route in self.routes:
            source = (actual / route).read_text()
            self.assertTrue(source.startswith("---\nlayout: null\n---"))
            self.assertIn("site.time | date:", source)
            self.assertEqual(source, (SITE / route).read_text())
        for scenario, as_of, text in (("stale", date(2026, 12, 23), "Dates need to be rechecked"),
                                       ("closed", date(2027, 1, 4), "Edition ended")):
            output = self.root / scenario
            build(output, self.manifest, eligible_data(as_of), release_requested=True, render_pages=True)
            self.assertTrue(self.routes <= tree(output).keys())
            body = (output / ("guides/nice-christmas-market.html" if scenario == "stale" else "guides/antibes-christmas-market.html")).read_text()
            self.assertIn(text, body)
            self.assertNotIn('datetime="2026-11-26"' if scenario == "stale" else 'datetime="2026-12-05"', body)
            self.assertIn('rel="canonical"', body)
            self.assertEqual((actual / "sitemap.xml").read_bytes(), (output / "sitemap.xml").read_bytes())

    def test_cancelled_approved_route_keeps_canonical_and_access_links(self):
        event = next(value for value in self.raw["events"] if value["city"] == "Monaco")
        event["editions"][0]["status"] = "cancelled"
        output = self.root / "cancelled-approved"
        build(output, self.manifest, eligible_data(AS_OF), release_requested=True, render_pages=True)
        for path in ("guides/monaco-christmas-village.html", "fr/guides/village-noel-monaco-depuis-antibes.html"):
            html = (output / path).read_text()
            self.assertIn("annulée" if path.startswith("fr") else "cancelled", html)
            self.assertIn(f'rel="canonical" href="{ORIGIN}/{path}"', html)
            self.assertIn("contact.html", html)
            self.assertNotIn('datetime="2026-12-04"', html)
            self.assertIn(f"{ORIGIN}/{path}", (output / "sitemap.xml").read_text())

    def test_allowlist_rejects_unapproved_route_rename(self):
        self.raw["hub"]["en"]["route"] = "/guides/fake-christmas-owner.html"
        with self.assertRaisesRegex(ValueError, "scoped production allowlist"):
            build(self.root / "renamed", self.manifest, eligible_data(AS_OF), release_requested=True)
