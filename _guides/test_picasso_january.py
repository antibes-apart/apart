"""Check both announcement windows and source ownership without inventing access."""
from datetime import date
import unittest

from build import site_manifest
from source_review_queue import report
from travel_guides import select

MUSEUM = "picasso-museum-antibes"
JANUARY = "antibes-month-1"
TICKET = "https://billetterie-picasso.antibes-juanlespins.com/cgi-bin/ProgATS/eCommerce?licence=06MUS_PICASSO01"
EXHIBITION = "https://www.antibes-juanlespins.com/information/agenda/exposition-claude-picasso-une-vie-en-marges-musee-picasso-1"
ACCESS = {"en": "12 to 24 January 2027 inclusive", "fr": "12 au 24 janvier 2027 inclus"}
CLAUDE = {"en": "through 10 January 2027", "fr": "jusqu’au 10 janvier 2027"}
PARTIAL = {"en": "Hans Hartung and Anna-Eva Bergman", "fr": "Hans Hartung et Anna-Eva Bergman"}
FALLBACK = {"en": "Check current gallery access and temporary exhibitions",
            "fr": "Vérifiez les espaces accessibles et les expositions temporaires"}
JAN_FALLBACK = {"en": "Before choosing a museum outing", "fr": "Avant de choisir une sortie au musée"}

class PicassoJanuaryTests(unittest.TestCase):
    def test_inclusive_windows_and_links(self):
        manifest = site_manifest()
        for day, exhibit, access in [
            ("2026-12-25", False, False), ("2026-12-26", True, True),
            ("2027-01-10", True, True), ("2027-01-11", False, True),
            ("2027-01-12", False, True), ("2027-01-24", False, True),
            ("2027-01-25", False, False),
        ]:
            with self.subTest(day=day):
                selected, _ = select(manifest["travel_guides"], manifest["travel_release"],
                                     date.fromisoformat(day), pages_source=False)
                copy = {f["id"]: html for f, html in selected}
                for lang in ("en", "fr"):
                    museum, jan = copy[MUSEUM][lang], copy[JANUARY][lang]
                    self.assertEqual(CLAUDE[lang] in museum, exhibit)
                    self.assertEqual(EXHIBITION in museum, exhibit)
                    self.assertEqual(ACCESS[lang] in museum, access)
                    self.assertEqual(ACCESS[lang] in jan, access)
                    self.assertEqual(PARTIAL[lang] in museum, access)
                    self.assertNotIn(PARTIAL[lang], jan)
                    self.assertEqual(FALLBACK[lang] in museum, not access)
                    self.assertEqual(JAN_FALLBACK[lang] in jan, not access)
                    self.assertIn(TICKET, museum)
                    self.assertIn(TICKET, jan)
                    route = manifest["travel_release"]["routes"][MUSEUM][lang]
                    self.assertIn('href="' + route + '"', jan)

    def test_review_queue_matches_exact_owners_and_historical_ends(self):
        for day, state_exhibit, state_access in [
            ("2026-12-25", "future", "future"),
            ("2027-01-10", "current", "current"),
            ("2027-01-11", "stale", "current"),
            ("2027-01-24", "stale", "current"),
            ("2027-01-25", "stale", "stale"),
        ]:
            rows = { (r["owner"], r["source_id"]): r
                for r in report(date.fromisoformat(day), 7)["rows"]
                if r["source_id"].startswith(("picasso-claude-exhibition-", "picasso-january-takedown-")) }
            self.assertEqual(set(rows), {(MUSEUM, "picasso-claude-exhibition-2027"),
                                        (MUSEUM, "picasso-january-takedown-2027"),
                                        (JANUARY, "picasso-january-takedown-2027")})
            for (owner, key), row in rows.items():
                exhibit = key == "picasso-claude-exhibition-2027"
                self.assertEqual(row["state"], state_exhibit if exhibit else state_access)
                self.assertEqual(row["effective_expires_on"], "2027-01-10" if exhibit else "2027-01-24")
                self.assertEqual(row["fallback_kind"], "withdraw" if exhibit else "fallback")
                self.assertEqual(set(row["routes"]), {"en", "fr"})
                if row["state"] == "stale":
                    self.assertEqual(row["attention"], "historical_scope_ended")
