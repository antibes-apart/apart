"""Offline locked-command and immutable round-chain regression tests."""

import base64
import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier, Lock
from unittest.mock import patch

import private
import test_cycle as fixture
from test_cycle import DAY, P


class Rounds(fixture.Harness):
    def setUp(self):
        super().setUp()
        self.legacy = self.prepare()
        self.template = self.read(P + "plan.json")
        self.cap = 500000

    def pin(self, name):
        commit, body = self.files[name]
        return private.receipt(name.split("/")[-1], commit, base64.b64decode(body))

    def plan(self, n, count=1, **changes):
        plan = self.read(P + "plan.json")
        rows = [
            dict(
                plan["selections"][0],
                seed=f"synthetic decision {n} {i}",
                decision="transport",
                focus=f"scenario round{n} topic{i}",
                stay_link="Synthetic regional overnight decision",
                anchor="existing",
            )
            for i in range(count)
        ]
        plan.update(
            schema="apart-plan/2",
            round=n,
            cap_micro_usd=self.cap,
            selections=rows,
            previous=None if n == 1 else self.pin(P + f"r{n - 1}-receipt.json"),
            finding="Synthetic previous finding requiring review",
            unanswered=f"Which distinct regional question remains for step {n}?",
        )
        plan["quote"]["limit"] = 50
        price = self.read(f"budget/apart/{DAY}/price.json")
        price["quote"] = plan["quote"]
        store = private.Storage("fake")
        plan["price_pin"] = store.put(f"budget/apart/{DAY}/r{n}-price.json", price)
        plan.update(changes)
        pin = store.put(P + f"r{n}-plan.json", plan)
        return f" {pin['storage_commit']} {pin['sha256']} {n}"

    def send(self, suffix):
        self.active = int(suffix[-1]) + 1
        return self.launch(
            "research", suffix, changes={"GITHUB_RUN_ID": str(self.active)}, cli=True
        )

    def vendor(self, url, headers, body=None):
        raw = super().vendor(url, headers, body)
        if body and self.mode == "full":
            self.assertEqual(json.loads(body)[0]["limit"], 50)
            task = raw["tasks"][0]
            task["cost"] = raw["cost"] = Decimal("0.018")
            monthly = [
                dict(year=2024 + i // 12, month=i % 12 + 1, search_volume=100)
                for i in range(24)
            ]
            rows = [
                dict(
                    keyword=f"synthetic idea {i}",
                    keyword_info=dict(monthly_searches=monthly),
                )
                for i in range(50)
            ]
            task["result"][0].update(items=rows, items_count=len(rows))
        return raw

    def test_full_chain(self):
        self.mode = "full"
        for n in (1, 2, 3):
            suffix = self.plan(n, 8)
            self.assertIsNone(self.send(suffix))
            rec = self.read(P + f"r{n}-receipt.json")
            self.assertEqual(rec["status"], "SETTLED")
            result = self.read(P + f"r{n}-result.json")
            self.assertEqual(result["cumulative_actual_micro_usd"], 144000 * n)
            self.assertEqual(len(result["parts"]), 8)
            for pin in result["parts"]:
                self.assertEqual(pin, self.pin(P + pin["file"]))
                self.assertLess(pin["bytes"], private.MAX_REPORT)
            self.assertTrue(self.send(suffix))
        self.assertTrue(self.send(suffix[:-1] + "4"))
        self.assertEqual(self.posts, 24)

    def test_two_modes_one_slot(self):
        self.assertIsNone(self.send(self.plan(1)))
        self.assertTrue(self.launch("research", self.legacy, cli=True))
        self.assertEqual(self.posts, 1)

    def test_legacy_blocks_round(self):
        self.launch("research", self.legacy)
        self.assertTrue(self.send(self.plan(1)))
        self.assertEqual(self.posts, 1)

    def test_combined_reservation_not_actual(self):
        self.cap = 35000
        self.assertIsNone(self.send(self.plan(1)))
        self.assertTrue(self.send(self.plan(2)))
        self.assertNotIn(P + "r2-claim.json", self.files)
        self.assertEqual(self.posts, 1)

    def test_gap_anchor(self):
        row = dict(
            self.template["selections"][0],
            anchor="gap",
            decision="lodging",
            focus="synthetic area",
            gap="Synthetic missing comparison",
            ownership_check="No dedicated owner after review",
            stay_link="Synthetic overnight rationale",
        )
        self.assertIsNone(self.send(self.plan(1, selections=[row])))

    def test_cross_locale_gap_actual_dispatch_payload_and_denial(self):
        baseline = self.files.copy()
        row = dict(
            self.template["selections"][0],
            seed="synthetic regional query",
            anchor="gap",
            decision="transport",
            focus="synthetic separate airport choice",
            gap="Synthetic missing transfer comparison",
            ownership_check="No dedicated owner after bilingual review",
            stay_link="Synthetic overnight relevance for this travel decision",
            market="RO", language="ro", evidence_language="en",
            locale_reason="Native Romanian query for related French Riviera decision",
        )
        self.assertIsNone(self.send(self.plan(1, selections=[row])))
        claim = self.read(P + "claim.json")
        self.assertEqual(claim["tasks"][0]["location_code"], 2642)
        self.assertEqual(claim["tasks"][0]["language_code"], "ro")
        self.assertEqual(self.read(P + "r1-receipt.json")["status"], "SETTLED")
        self.files = baseline.copy()
        self.assertTrue(self.send(self.plan(1, selections=[dict(row, locale_reason="")])))
        self.assertNotIn(P + "claim.json", self.files)
        self.assertEqual(self.posts, 1)

    def test_denials(self):
        self.assertIsNone(self.send(self.plan(1)))
        baseline = self.files.copy()
        old = self.read(P + "r1-plan.json")["selections"][0]
        for changes in [
            dict(
                selections=[
                    dict(old, seed="SYNTHÉTIC decision 1 0", focus="other focus")
                ]
            ),
            dict(
                selections=[
                    dict(
                        old,
                        seed="different synthetic seed",
                        focus="topic0 scenario round1",
                    )
                ]
            ),
            dict(unanswered=""),
            dict(finding=""),
            dict(cap_micro_usd=500001),
            dict(previous=self.pin(P + "r1-result.json")),
            dict(round=3),
            dict(
                selections=[
                    dict(old, anchor="gap", focus="new focus", seed="other seed")
                ]
            ),
        ]:
            self.files = baseline.copy()
            self.assertTrue(self.send(self.plan(2, **changes)))
            self.assertEqual(self.posts, 1)

    def test_timeout_and_overquote(self):
        baseline = self.files.copy()
        for mode in ("timeout", "over"):
            self.files = baseline.copy()
            self.mode = mode
            suffix = self.plan(1, 2)
            self.assertTrue(self.send(suffix))
            self.assertTrue(self.send(suffix))
            self.assertTrue(self.send(self.plan(2)))
        self.assertEqual(self.posts, 2)

    def test_pinned_predecessor_and_parts(self):
        self.assertIsNone(self.send(self.plan(1)))
        suffix = self.plan(2)
        baseline = self.files.copy()
        for name in ("r1-task-1", "r1-receipt", "r1-result", "claim", "r1-plan"):
            for corrupt in (False, True):
                self.files = baseline.copy()
                path = P + name + ".json"
                commit, _ = self.files.pop(path)
                if corrupt:
                    self.files[path] = commit, base64.b64encode(b"{}").decode()
                self.assertTrue(self.send(suffix))
                self.assertEqual(self.posts, 1)

    def test_concurrent_commands(self):
        suffix = self.plan(1)
        wait = Barrier(2, timeout=10)
        lock = Lock()

        def race(path, body=None, expected=200):
            if body and path.endswith("/claim.json"):
                wait.wait()
            with lock:
                return self.api(path, body, expected)

        # Distinct event files as on separate runners, one shared create-only store.
        self.active = 2
        with (
            patch("private.Storage.api", side_effect=race),
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            results = list(
                pool.map(
                    lambda i: self.launch(
                        "research",
                        suffix,
                        cli=True,
                        changes={
                            "GITHUB_RUN_ID": str(i),
                            "GITHUB_EVENT_PATH": self.temp.name + f"/event-{i}",
                        },
                    ),
                    [2, 3],
                )
            )
        self.assertEqual(results.count(None), 1)
        self.assertEqual(self.posts, 1)

    def test_cutoff_and_fresh_price(self):
        baseline = self.files.copy()
        for count in (0, 9):
            self.files = baseline.copy()
            self.assertTrue(self.send(self.plan(1, count)))
        self.files = baseline.copy()
        self.assertIsNone(self.send(self.plan(1)))
        old = self.read(P + "r1-plan.json")
        suffix = self.plan(2, price_pin=old["price_pin"])
        self.assertTrue(self.send(suffix))
        self.assertNotIn(P + "r2-claim.json", self.files)

    def test_stop_after_failed_part_write(self):
        suffix = self.plan(1, 2)

        def fail_part(path, body=None, expected=200):
            if body and path.endswith("task-1.json"):
                raise TimeoutError
            return self.api(path, body, expected)

        with patch("private.Storage.api", side_effect=fail_part):
            self.assertTrue(self.send(suffix))
        self.assertEqual(self.read(P + "r1-result.json")["status"], "UNCERTAIN")
        self.assertTrue(self.send(suffix))
        self.assertTrue(self.send(self.plan(2)))
        self.assertEqual(self.posts, 1)

    def test_reject_changed_slot_or_failed_run(self):
        self.assertIsNone(self.send(self.plan(1)))
        suffix = self.plan(2)
        with patch.object(private.Storage, "current", return_value=b"changed"):
            self.assertTrue(self.send(suffix))

        def failed(url, headers):
            response = self.github(url, headers)
            if response["id"] == 2:
                response["conclusion"] = "failure"
            return response

        with patch("run.request", side_effect=failed):
            self.assertTrue(self.send(suffix))
        self.assertEqual(self.posts, 1)
