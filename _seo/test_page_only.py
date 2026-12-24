"""Synthetic owner command through private receipt and offline cohort CLI."""

import base64
from datetime import date
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import evidence
import measure_cohorts as cohorts
import private
from test_cycle import DAY, G, Harness


def row(url, clicks=0):
    return dict(keys=[url], clicks=clicks, impressions=4, ctr=clicks / 4, position=5.5)


class PageEvidence(Harness):
    def test_owner_command_and_offline_report(self):
        requests = []
        home = evidence.SITE

        def google(url, headers, body):
            response = self.google(url, headers, body)
            if "responseAggregationType" in response:
                requests.append(json.loads(body))
                if len(requests) == 1:
                    response["rows"] = [row(home), row(home + "?variant", 1)]
                else:
                    response["rows"] = [row(home + "about.html", 2)]
            return response

        with patch("evidence.request", side_effect=google):
            self.assertIsNone(self.launch(cli=True))
        self.assertEqual([(r["startDate"], r["endDate"]) for r in requests],
                         [("2026-11-20", "2026-12-17"), ("2026-10-23", "2026-11-19")])
        self.assertTrue(all(r["aggregationType"] == "byPage" and r["startRow"] == 0
                            for r in requests))
        receipt = self.read(G + "receipt.json")
        root = Path(self.temp.name)
        for name in ("page-only.json", "receipt.json", "evidence.json"):
            (root / name).write_bytes(base64.b64decode(self.files[G + name][1]))
        commit = self.files[G + "page-only.json"][0]
        blob = (root / "page-only.json").read_bytes()
        report = self.read(G + "evidence.json")
        self.assertEqual(set(report["data"]["tables"]), set(evidence.QUERIES))
        for bad, ref in [(blob + b" ", commit), (blob, "f" * 40)]:
            with self.assertRaises(ValueError):
                cohorts.read_page_only(bad, ref, receipt, report)
        for key, value in [("startDate", DAY), ("dimensions", ["page", "country"]),
                           ("dataState", "all"), ("type", "image")]:
            changed = json.loads(blob)
            changed["data"]["windows"]["previous"]["scope"][key] = value
            raw = private.encode(changed)
            pin = private.receipt("page-only.json", commit, raw)
            with self.assertRaisesRegex(ValueError, "scope"):
                cohorts.read_page_only(raw, commit, dict(receipt, page_only=pin), report)

        for change in ({"file": "other.json"}, {"bytes": len(blob) + 1}):
            wrong = dict(receipt, page_only=receipt["page_only"] | change)
            with self.assertRaises(ValueError):
                cohorts.read_page_only(blob, commit, wrong, report)
        changed = json.loads(blob)
        changed["data"]["windows"]["current"]["truncated"] = True
        raw = private.encode(changed)
        pin = private.receipt("page-only.json", commit, raw)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            cohorts.read_page_only(raw, commit, dict(receipt, page_only=pin), report)

        inventory = root / "inventory.csv"
        subprocess.run([sys.executable, "-B", "_guides/canonical_inventory.py", ".",
                        inventory, "--as-of", DAY], cwd=evidence.ROOT, check=True,
                       capture_output=True)
        output = root / "output.json"
        process = subprocess.run([
            sys.executable, "-B", "_seo/measure_cohorts.py", "--inventory", inventory,
            "--inventory-sha256", cohorts.digest(inventory.read_bytes()),
            "--receipt", root / "receipt.json", "--evidence", root / "evidence.json",
            "--page-only", root / "page-only.json", "--page-storage-commit", commit,
            "--output", output], cwd=evidence.ROOT, capture_output=True, check=True)
        self.assertNotIn(home.encode(), process.stdout + process.stderr)
        result = json.loads(output.read_bytes())
        self.assertEqual(result["page_only_coverage"]["current"]["unmatched"], 1)
        pages = {p["canonical"]: p["page_only"] for p in result["pages"]}
        self.assertEqual(len(pages), 195)
        self.assertEqual(pages[home]["current"]["clicks"], 0)
        self.assertIsNone(pages[home]["previous"])
        self.assertEqual(pages[home + "about.html"]["previous"],
                         dict(clicks=2, impressions=4, ctr=0.5, position=5.5))
        shortlist = root / "link-review.json"
        process = subprocess.run([
            sys.executable, "-B", "_seo/link_review.py", "--inventory", inventory,
            "--inventory-sha256", cohorts.digest(inventory.read_bytes()),
            "--receipt", root / "receipt.json", "--evidence", root / "evidence.json",
            "--page-only", root / "page-only.json", "--page-storage-commit", commit,
            "--as-of", DAY, "--output", shortlist], cwd=evidence.ROOT, capture_output=True, check=True)
        self.assertNotIn(home.encode(), process.stdout + process.stderr)
        reviewed = json.loads(shortlist.read_bytes())
        self.assertEqual(reviewed["page_only_pin"], receipt["page_only"])
        self.assertEqual(reviewed["observed_current_pages"], 1)
        self.assertEqual(reviewed["missing_current_pages"], 194)
        self.assertEqual(reviewed["authority"], [])
        self.assertEqual(reviewed["weak"], [])
        self.assertEqual(reviewed["candidate_pairs"], [])
        self.assertEqual(self.posts, 0)

    @patch("evidence.PAGE_LIMIT", 1)
    @patch("evidence.PAGE_BATCHES", 2)
    def test_pagination_and_cap(self):
        home = evidence.SITE
        scope = evidence.page_scope(date.fromisoformat(DAY), 0)
        first = dict(rows=[row(home)], responseAggregationType="byPage")
        for rows in ([], [row(home + "other")]):
            with patch("evidence.request", side_effect=[
                first, dict(rows=rows, responseAggregationType="byPage")
            ]) as calls:
                window = evidence.page_window({}, [home], scope)
                self.assertEqual(window["truncated"], bool(rows))
                self.assertEqual(json.loads(calls.call_args.args[2])["startRow"], 1)
        with patch("evidence.request", return_value=first), self.assertRaises(ValueError):
            evidence.page_window({}, [home], scope)

    def test_bad_provider_rows(self):
        for response in [dict(responseAggregationType="byProperty"),
                         dict(responseAggregationType="byPage", rows=None),
                         dict(responseAggregationType="byPage",
                              rows=[dict(row(evidence.SITE), clicks=True)])]:
            with patch("evidence.request", return_value=response), self.assertRaises(ValueError):
                evidence.page_window({}, [], {})
