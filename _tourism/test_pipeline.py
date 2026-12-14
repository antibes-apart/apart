"""Offline regressions for source import, normalization, freshness and release."""
from copy import deepcopy
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.error import HTTPError, URLError

from acquire import URL, insee_records, refresh_insee
from pipeline import ROOT, diff, dump, load_sources, read_json, snapshot

TODAY = date(2026, 12, 14)
CSV = ("\ufeffTYPECOM,COM,REG,DEP,LIBELLE\r\n"
       "COM,06004,93,06,Antibes\r\nCOM,06027,93,06,Cagnes-sur-Mer\r\n"
       "COMD,06004,93,06,Excluded delegated commune\r\n").encode("utf-8")
PLACE = "place:fixture:library"
STOP = "stop:fixture:rail"
FARE = "cost:fixture:fare"
WALK = "walk:apart:antibes-rail-to-bus"
COMPONENT = "component:fixture:library-visit"
LICENSED = {"area:insee:06004", "place:museofile:m0867",
            "amenity:apart:albert-camus", "amenity:apart:semboules"}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.sources = load_sources(ROOT / "sources.json")
        self.pilot = [row for path in sorted((ROOT / "snapshots").glob("*.json"))
                      for row in read_json(path)]
        self.before = read_json(ROOT / "fixtures/before.json")
        self.after = read_json(ROOT / "fixtures/after.json")

    def build(self, rows, as_of=TODAY, view="reference"):
        return snapshot(as_of, self.pilot + rows, self.sources, view, include_synthetic=True)

    def test_replay_and_one_upstream_change(self):
        one = self.build(self.before)
        self.assertEqual(dump(one), dump(self.build(list(reversed(self.before)))))
        self.assertEqual([0], [i for i, row in enumerate(self.before) if row != self.after[i]])
        self.assertEqual(diff(one, self.build(self.after)),
                         {"added": [], "changed": [COMPONENT, PLACE], "removed": []})
        self.assertEqual(one["diagnostics"]["duplicate_facts"], 1)
        self.assertEqual(len(one["entities"]), 12)

    def test_stale_and_future_facts_are_omitted(self):
        stale = self.build(self.before)
        self.assertEqual({item["field"] for item in stale["diagnostics"]["expired"]},
                         {"timetable_url", "fare", "hours_url"})
        self.assertNotIn("hours_url", stale["entities"][PLACE]["fields"])
        self.assertNotIn("timetable_url", stale["entities"][STOP]["fields"])
        self.assertNotIn(FARE, stale["entities"])
        self.assertNotIn(WALK, self.build([], date(2027, 3, 14))["entities"])

        sample = deepcopy(self.before)
        sample[4]["observed_on"] = "2026-12-13"
        sample[5]["observed_on"] = "2026-12-08"
        fresh = self.build(sample)
        self.assertIn("timetable_url", fresh["entities"][STOP]["fields"])
        self.assertIn(FARE, fresh["entities"])
        # The fare refers to a station only observed on the following day.
        sample[3]["observed_on"] = "2026-12-15"
        self.assertNotIn(FARE, self.build(sample)["entities"])

    def test_conflicting_duplicate_fails(self):
        conflicting = deepcopy(self.before[0])
        conflicting["fields"]["name.fr"] = "Bibliothèque contradictoire"
        with self.assertRaisesRegex(ValueError, "conflicting name.fr"):
            self.build([*self.before, conflicting])

    def test_latest_eligible_version_has_no_stale_fallback(self):
        inputs = deepcopy(self.before)
        old = {**inputs[2], "observed_on": "2026-12-03", "fields": {
            "hours_url": "https://example.invalid/newer"}, "valid_until": "2026-12-13"}
        latest = {**old, "observed_on": "2026-12-10"}
        previous = {**old, "fields": {"hours_url": "https://example.invalid/older"},
                    "valid_until": "2026-12-17"}
        data = self.build([*inputs, previous, latest])
        self.assertNotIn("hours_url", data["entities"][PLACE]["fields"])

    def test_normalization_and_invalid_coordinate(self):
        inputs = deepcopy(self.before)
        inputs[0]["fields"]["name.en"] = "  E\u0301tage   test  "
        point = inputs[0]["fields"]
        point["coordinates"] = [7.123456789, 43.9]
        fields = self.build(inputs)["entities"][PLACE]["fields"]
        self.assertEqual(fields["name.en"]["value"], "Étage test")
        self.assertEqual(fields["coordinates"]["value"], [7.123457, 43.9])
        point["coordinates"] = [7.1, 143.0]
        with self.assertRaisesRegex(ValueError, "WGS84"):
            self.build(inputs)

    def test_release_allowlist_and_dependency_closure(self):
        result = self.build(self.before, view="eligible")
        self.assertEqual(set(result["entities"]), LICENSED)
        self.assertEqual(result["diagnostics"], {})
        self.assertNotIn("fixture", dump(result))
        self.assertNotIn("sncf", dump(result))
        for entity in result["entities"].values():
            for fact in entity["fields"].values():
                for evidence in fact["provenance"]:
                    self.assertEqual(evidence["licence"], "Etalab-2.0")
                    self.assertTrue(evidence["attribution"])
                    self.assertTrue(evidence["url"].startswith("https://"))

    def test_block_unknown_fact_and_media(self):
        unsafe = deepcopy(self.pilot[0])
        unsafe["fields"]["image"] = "https://example.invalid/photo.jpg"
        with self.assertRaisesRegex(ValueError, "unapproved field image"):
            self.build([unsafe])
        unsafe = {**self.before[0], "source": "sncf-stations"}
        with self.assertRaisesRegex(ValueError, "awaits rights review"):
            self.build([unsafe])

    def test_local_insee_csv_import(self):
        rows = insee_records(CSV, TODAY)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fields"], {"name.fr": "Antibes", "department_code": "06",
                                             "region_code": "93"})
        self.assertEqual(rows[0]["url"], URL)
        with self.assertRaisesRegex(ValueError, "one Antibes"):
            insee_records(CSV.replace(b"06004", b"06005"), TODAY)
        with TemporaryDirectory() as temporary:
            csv_path = Path(temporary) / "cog.csv"
            csv_path.write_bytes(CSV)
            output = subprocess.check_output([
                sys.executable, "-B", str(ROOT / "pipeline.py"), "build",
                "--as-of", TODAY.isoformat(), "--insee-csv", str(csv_path),
                "--insee-observed-on", TODAY.isoformat(),
            ])
        self.assertEqual(json.loads(output)["entities"]["area:insee:06004"]["fields"]
                         ["name.fr"]["provenance"][0]["url"], URL)


class FakeResponse(io.BytesIO):
    status = 200

    def __init__(self, data=CSV):
        super().__init__(data)
        self.headers = {"ETag": '"edition-1"'}


class FakeOpener:
    def __init__(self, *responses):
        self.responses = iter(responses)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        if request.full_url != URL or timeout != 10:
            raise AssertionError("Fetch must use the fixed URL and a bounded timeout")
        reply = next(self.responses)
        if isinstance(reply, Exception):
            raise reply
        return reply


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 14, tzinfo=timezone.utc).timestamp()
        self.waited = []

    def sleep(self, delay):
        self.waited.append(delay)
        self.now += delay

    def fetch(self, cache, opener):
        return refresh_insee(cache, opener=opener, now=lambda: self.now, sleep=self.sleep)

    def test_retry_cache_and_conditional_request(self):
        opener = FakeOpener(HTTPError(URL, 429, "Rate limited", {"Retry-After": "3"}, None),
                            FakeResponse(), HTTPError(URL, 304, "Not modified", {}, None))
        with TemporaryDirectory() as temporary:
            cache = Path(temporary)
            first = self.fetch(cache, opener)
            self.assertEqual(first["status"], "downloaded")
            self.assertEqual(self.waited, [3])
            self.assertEqual(Path(first["csv"]).read_bytes(), CSV)
            self.assertEqual(self.fetch(cache, opener)["status"], "cache-hit")
            self.assertEqual(len(opener.requests), 2)
            self.now += 86400
            again = self.fetch(cache, opener)
            self.assertEqual(again["status"], "not-modified")
            self.assertEqual(opener.requests[-1].get_header("If-none-match"), '"edition-1"')
            self.assertEqual(first["observed_on"], again["observed_on"])
            self.assertEqual(first["sha256"], again["sha256"])

    def test_corrupt_upstream_preserves_snapshot_and_long_retry_is_deferred(self):
        opener = FakeOpener(FakeResponse(), FakeResponse(b"invalid response"),
                            HTTPError(URL, 429, "Rate limited", {"Retry-After": "300"}, None))
        with TemporaryDirectory() as temporary:
            cache = Path(temporary)
            first = self.fetch(cache, opener)
            self.now += 86400
            with self.assertRaisesRegex(ValueError, "CSV headers"):
                self.fetch(cache, opener)
            self.assertEqual(read_json(cache / "insee-cog.json")["sha256"], first["sha256"])
            with self.assertRaises(HTTPError):
                self.fetch(cache, opener)
            with self.assertRaisesRegex(ValueError, "longer delay"):
                self.fetch(cache, opener)
            self.assertEqual(len(opener.requests), 3)

    def test_network_policy_denial_is_not_retried(self):
        opener = FakeOpener(URLError(OSError("Tunnel connection failed: 403 Forbidden")))
        with TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(URLError, "403 Forbidden"):
                self.fetch(Path(temporary), opener)
        self.assertEqual(len(opener.requests), 1)
        self.assertEqual(self.waited, [])


if __name__ == "__main__":
    unittest.main()
