"""Approved European markets, localized query vs canonical evidence, no live calls."""
import unittest
from datetime import datetime, timezone
from copy import deepcopy
import evidence
import paid


NOW = datetime(2026, 12, 22, 3, 0, tzinfo=timezone.utc)
URL = "https://www.apartantibes.com/guides/day-trip-saint-tropez-without-car-from-antibes.html"
SOURCE = "https://www.saint-tropez.fr/decouvrir/transports/"


class MarketLocaleTests(unittest.TestCase):
    def setUp(self):
        self.base = dict(
            pages={URL: dict(language="en", current=True, owner="saint-tropez-without-car",
                             sources={SOURCE: [dict(current=True)]})},
            proposals=[], tables={"page,country": []},
        )
        self.plan = dict(reviewed_utc=NOW.isoformat(), cap_micro_usd=500000,
                         quote=dict(endpoint=paid.ENDPOINT, base_micro_usd=12000,
                                    per_result_micro_usd=120, limit=50),
                         selections=[dict(seed="regional traveller decision", market="DE",
                                          language="de", url=URL,
                                          reason="A source-qualified regional travel decision",
                                          context_source=SOURCE, evidence_language="en",
                                          locale_reason="Native German query for related French Riviera intent",
                                          anchor="gap")])

    def compile(self, row=None, base=None):
        plan = deepcopy(self.plan)
        if row:
            plan["selections"][0].update(row)
        return paid.compile_batch(plan, self.base if base is None else base, NOW, expanded=True)

    def test_exact_supported_pairs(self):
        expected = {
            ("AT","de",2040), ("BE","fr",2056), ("BE","nl",2056), ("BE","de",2056),
            ("CZ","cs",2203), ("FR","fr",2250), ("DE","de",2276),
            ("HU","hu",2348), ("IE","en",2372), ("IT","it",2380), ("NL","nl",2528),
            ("PL","pl",2616), ("PT","pt",2620), ("RO","ro",2642), ("SK","sk",2703),
            ("ES","es",2724), ("CH","de",2756), ("CH","fr",2756), ("CH","it",2756),
            ("GB","en",2826),
        }
        actual={(m,l,spec["location_code"]) for m,spec in evidence.MARKETS.items() for l in spec["languages"]}
        self.assertEqual(actual, expected)
        for market,lang,code in expected:
            task, = self.compile(dict(market=market, language=lang))
            self.assertEqual((task["location_code"],task["language_code"],task["limit"]),(code,lang,50))
            self.assertEqual(task["keywords"],["regional traveller decision"])
            self.assertFalse(task["include_serp_info"])
            self.assertFalse(task["include_clickstream_data"])

    def test_rejects_non_scope_wrong_pair_and_unreviewed_locale(self):
        for row in (dict(market="US", language="en"), dict(market="CA", language="en"),
                    dict(market="AU", language="en"), dict(market="LU", language="fr"),
                    dict(market="NL", language="fr"), dict(market="BE", language="en"),
                    dict(language="xx"), dict(evidence_language="de"), dict(locale_reason=""),
                    dict(context_source="https://not-current.invalid/")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.compile(row)
        base=deepcopy(self.base);base["pages"][URL]["sources"][SOURCE][0]["current"]=False
        with self.assertRaises(ValueError):
            self.compile(base=base)
        base=deepcopy(self.base);base["pages"][URL]["current"]=False
        with self.assertRaises(ValueError):
            self.compile(base=base)

    def test_two_native_languages_same_origin_market_not_duplicate(self):
        plan=deepcopy(self.plan)
        plan["selections"]=[dict(plan["selections"][0],market="BE",language="nl"),
                            dict(plan["selections"][0],market="BE",language="fr")]
        self.assertEqual([t["language_code"] for t in paid.compile_batch(plan,self.base,NOW,expanded=True)],["nl","fr"])
        plan["selections"][1]["language"]="nl"
        with self.assertRaises(ValueError):
            paid.compile_batch(plan,self.base,NOW,expanded=True)

    def test_new_canonical_owners_from_release_not_historical_fallback_slug(self):
        pages=evidence.inventory(NOW.date())
        self.assertEqual(len(pages),197)
        for route in ("guides/day-trip-saint-tropez-without-car-from-antibes.html",
                      "fr/guides/excursion-saint-tropez-sans-voiture-depuis-antibes.html"):
            page=pages[evidence.SITE+route]
            self.assertEqual(page["owner"],"saint-tropez-without-car")
            self.assertEqual(page["group"],"trips")
            self.assertEqual(page["publication_cohort"],"travel-ab")
        for route in ("guides/four-day-family-french-riviera-without-car.html",
                      "fr/guides/itineraire-famille-4-jours-cote-azur-sans-voiture.html"):
            page=pages[evidence.SITE+route]
            self.assertEqual(page["owner"],"four-day-family-car-free-stay")
            self.assertEqual(page["group"],"trips")
            self.assertEqual(page["publication_cohort"],"family-itinerary")
        pairs={}
        for page in pages.values():
            pairs.setdefault(page["owner"],[]).append(page["language"])
        self.assertTrue(all(sorted(langs)==["en","fr"] for langs in pairs.values() if len(langs)>1))
