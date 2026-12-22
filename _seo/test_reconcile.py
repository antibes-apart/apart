"""No network; test the free-only reconciliation path and sealed evidence."""
import hashlib
import json
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch
from urllib.error import HTTPError

import dispatch
import private
import reconcile
import test_rounds as fixture
from test_cycle import DAY, NOW, P, SHA, Harness

START = NOW - timedelta(minutes=10)
END = START + timedelta(seconds=30)
STAMP = START.strftime("%Y-%m-%d %H:%M:%S +00:00")
DONE = END.strftime("%Y-%m-%d %H:%M:%S +00:00")


def task(i):
    return dict(keywords=[f"synthetic seed {i}"], language_code="en", location_code=2826,
                limit=50, closely_variants=True, include_clickstream_data=False, include_serp_info=False)


def row(i, t, cost="0.018", done=DONE, status="20000"):
    return dict(id=f"00000000-0000-0000-0000-{i:012d}", url=reconcile.PROVIDER_PATH,
                datetime_posted=STAMP, datetime_done=done, status=status,
                cost=Decimal(cost), metadata=t.copy())


class ReconcileRows(unittest.TestCase):
    def setUp(self):
        self.tasks = [task(i) for i in range(1, 5)]
        self.rows = [row(i, t) for i, t in enumerate(self.tasks[:2], 1)]

    def match(self, rows):
        return reconcile.reconcile_rows(rows, self.tasks, [18000], START, END)

    def test_exact_and_no_raw_metadata(self):
        status, cost, matched = self.match(self.rows)
        self.assertEqual((status, cost), ("PROVIDER_HISTORY_COMPLETED", 36000))
        self.assertNotIn("metadata", matched[0])
        self.assertNotIn("keywords", matched[1])

    def test_missing_and_pending(self):
        self.assertEqual(self.match(self.rows[:1])[:2], ("NO_PROVIDER_RECORD", None))
        self.rows[1]["datetime_done"] = None
        self.assertEqual(self.match(self.rows)[:2], ("PROVIDER_HISTORY_PENDING", None))
        self.rows[1].update(datetime_done=DONE, status="20100")
        self.assertEqual(self.match(self.rows)[:2], ("PROVIDER_HISTORY_PENDING", None))

    def test_completed_error_still_reports_cost(self):
        self.rows[1].update(status="50401", cost=Decimal("0"))
        self.assertEqual(self.match(self.rows)[:2], ("PROVIDER_HISTORY_COMPLETED", 18000))

    def test_denials(self):
        for rows in (
            self.rows[1:],
            self.rows + [row(3, self.tasks[2])],
            self.rows + [row(3, self.tasks[1])],
            [dict(self.rows[0], cost=Decimal("0.019")), self.rows[1]],
            [self.rows[0], dict(self.rows[1], metadata={})],
            [self.rows[0], dict(self.rows[1], metadata=dict(self.tasks[1], limit=20))],
            [self.rows[0], dict(self.rows[1], datetime_posted="2026-12-21 08:49:50 +00:00")],
        ):
            with self.assertRaises((ValueError, KeyError)):
                self.match(rows)

    def test_source_run_window(self):
        identity = dict(run="42", attempt=1, commit=SHA, cycle=DAY)
        run = dict(id=42, run_attempt=1, repository=dict(id=dispatch.REPO_ID),
                   event="issue_comment", actor=dict(login=dispatch.OWNER),
                   head_sha=SHA, head_branch="main", path=".github/workflows/apart-seo-research.yml",
                   status="completed", conclusion="failure", run_started_at=START.isoformat())
        job = dict(name="private", run_id=42, head_sha=SHA,
                   status="completed", conclusion="failure",
                   steps=[dict(name="Run python3 -B _seo/run.py research", status="completed",
                               conclusion="failure", started_at=START.astimezone(timezone(timedelta(hours=-8))).isoformat(),
                               completed_at=END.astimezone(timezone(timedelta(hours=-8))).isoformat())])
        with patch("reconcile.request", side_effect=[run, dict(total_count=1, jobs=[job])]) as req:
            self.assertEqual(reconcile.source_window({"GITHUB_TOKEN": "fixture"}, identity, NOW),
                             (START, END))
            self.assertTrue(req.call_args.args[0].endswith("/attempts/1/jobs?per_page=100"))
        with patch("reconcile.request", side_effect=[run, dict(total_count=1, jobs=[dict(job, run_attempt=2)])]):
            with self.assertRaises(ValueError):
                reconcile.source_window({"GITHUB_TOKEN": "fixture"}, identity, NOW)
        with patch("reconcile.request", return_value=dict(run, conclusion="success")):
            with self.assertRaises(ValueError):
                reconcile.source_window({"GITHUB_TOKEN": "fixture"}, identity, NOW)
        with patch("reconcile.request", side_effect=[run, dict(total_count=1, jobs=[job])]):
            with self.assertRaises(ValueError):
                reconcile.source_window({"GITHUB_TOKEN": "fixture"}, identity, END + timedelta(minutes=1))

    def test_sanitized_diagnostic(self):
        def fail(env, now, mark):
            mark("provider-request")
            raise HTTPError("https://secret.invalid/?key=private", 403, "private", {}, None)
        with patch("reconcile.run", side_effect=fail):
            self.assertEqual(reconcile.main({}, NOW),
                             "Apart cost reconciliation halted [provider-request] HTTP 403. Check private report before further action.")
        def malformed(env, now, mark):
            mark("provider-envelope")
            raise ValueError("private raw data")
        with patch("reconcile.run", side_effect=malformed):
            self.assertEqual(reconcile.main({}, NOW),
                             "Apart cost reconciliation halted [provider-envelope]. Check private report before further action.")

    def test_provider_format_and_five_saved_no_sixth(self):
        tasks = [task(i) for i in range(1, 9)]
        rows = [row(i, t) for i, t in enumerate(tasks[:5], 1)]
        for r in rows:
            r["url"] = reconcile.ENDPOINT + "/"
            r["status"] = 20000
            r["datetime_posted"] = START.strftime("%Y-%m-%d %H-%M-%S +00:00")
            r["metadata"]["location_code"] = "2826"
            r["metadata"]["limit"] = "50"
            r["metadata"].pop("closely_variants")
            r["metadata"]["include_serp_info"] = "false"
            r["metadata"]["arbitrary_secret"] = "NEVER PERSIST"
            r["metadata"]["tag"] = "PRIVATE TAG"
        state, exact, matched = reconcile.reconcile_rows(rows, tasks, [18000] * 5, START, END)
        self.assertEqual((state, exact, len(matched)), ("NO_PROVIDER_RECORD", None, 5))
        self.assertEqual(matched[0]["unreported_options"], ["closely_variants"])
        diagnostics = reconcile.candidate_diagnostics(rows, tasks)
        self.assertEqual(len(diagnostics["rows"]), 5)
        first = diagnostics["rows"][0]
        self.assertEqual(first["candidate_indices"], [1])
        self.assertEqual(first["candidate_fields"][0]["fields"]["closely_variants"], "missing")
        self.assertEqual(first["status_code"], "20000")
        self.assertEqual(first["cost_micro_usd"], 18000)
        encoded = json.dumps(diagnostics)
        for forbidden in ("NEVER PERSIST", "PRIVATE TAG", "arbitrary_secret", "synthetic seed"):
            self.assertNotIn(forbidden, encoded)
        # Sparse metadata is not evidence that the first unsaved request was billed.
        extra = row(6, tasks[5])
        extra["metadata"].pop("closely_variants")
        with self.assertRaises(ValueError):
            reconcile.reconcile_rows(rows + [extra], tasks, [18000] * 5, START, END)
        # Unknown endpoint or nested metadata gets shape-only diagnostics, no raw content.
        strange = dict(rows[0], metadata={"data": {"keywords": ["PRIVATE NESTED"]}})
        diag = reconcile.candidate_diagnostics([strange], tasks)["rows"][0]
        self.assertEqual(diag["metadata_data_shape"], "object")
        self.assertNotIn("id", diag)
        self.assertNotIn("PRIVATE NESTED", json.dumps(diag))

    def test_exact_free_url_envelope(self):
        task_response = dict(status_code=20000, cost=0, path=["v3", "dataforseo_labs", "id_list"],
                             result=self.rows, result_count=2)
        raw = dict(status_code=20000, cost=0, tasks_count=1, tasks_error=0, tasks=[task_response])
        env = dict(DATAFORSEO_LOGIN="fixture", DATAFORSEO_PASSWORD="fixture")
        with patch("reconcile.request", return_value=raw) as req:
            window, rows = reconcile.free_list(env, START, END)
            self.assertEqual(req.call_args.args[0], reconcile.FREE)
            self.assertTrue(window["include_metadata"])
            self.assertEqual(json.loads(req.call_args.args[2]), [window])
            self.assertEqual(rows, self.rows)
        for override in (dict(cost=Decimal("0.01")), dict(tasks=[dict(task_response, result_count=999)])):
            with patch("reconcile.request", return_value=dict(raw, **override)):
                with self.assertRaises(ValueError):
                    reconcile.free_list(env, START, END)


class Sealed(fixture.Rounds):
    def test_reconciliation_seal(self):
        self.mode = "full"
        self.assertIsNone(self.send(self.plan(1)))
        self.mode = "timeout"
        self.assertTrue(self.send(self.plan(2, 2)))
        store = private.Storage("fake")
        digest = hashlib.sha256(store.current(P + "r2-receipt.json")).hexdigest()
        cmd = dict(round=2, cycle=DAY, source_receipt_sha256=digest)
        root, identity, claim, result, saved, prior = reconcile.read_sealed(store, cmd)
        self.assertEqual(root, P)
        self.assertEqual(prior, 18000)
        self.assertEqual(saved, [])
        self.assertEqual(result["status"], "UNCERTAIN")
        template = self.files.copy()
        env = dict(SEO_OPS_STORAGE_TOKEN="fake", GITHUB_RUN_ID="100")
        responses = [row(1, claim["tasks"][0])]
        with patch("reconcile.command", return_value=cmd), patch("reconcile.source_window", return_value=(START, END)), patch("reconcile.free_list", return_value=({}, responses)):
            reconcile.run(env, NOW)
        report = self.read(P + "r2-reconciliation-100.json")
        self.assertEqual(report["provider_cycle_actual_micro_usd"], 36000)
        self.assertEqual(report["original_status"], "UNCERTAIN")
        prov = self.read(P + "r2-reconciliation-100-provider.json")
        self.assertEqual(prov["request_cost_micro_usd"], 0)
        self.assertEqual(prov["provider_row_count"], 1)
        self.assertNotIn("metadata", prov)
        self.assertEqual(report["provider_receipt"]["file"], "r2-reconciliation-100-provider.json")
        self.assertEqual(self.posts, 2)
        self.assertEqual(template, {k: self.files[k] for k in template})
        # A rejected matching step still leaves the zero-cost response receipt,
        # without storing raw metadata or pretending the paid run succeeded.
        with patch("reconcile.command", return_value=cmd), patch("reconcile.source_window", return_value=(START, END)), patch("reconcile.free_list", return_value=({}, [row(3, claim["tasks"][1])])):
            self.assertRaises(ValueError, reconcile.run, dict(env, GITHUB_RUN_ID="101"), NOW)
        self.assertIn(P + "r2-reconciliation-101-provider.json", self.files)
        self.assertNotIn(P + "r2-reconciliation-101.json", self.files)
        diagnosis = self.read(P + "r2-reconciliation-101-diagnostic.json")
        self.assertEqual(diagnosis["reason"], "unexpected later provider task")
        self.assertEqual(diagnosis["known_cycle_actual_micro_usd"], 18000)
        with self.assertRaises(ValueError):
            reconcile.read_sealed(store, dict(cmd, source_receipt_sha256="0" * 64))

    def test_reconcile_dispatch(self):
        own = dict(login=dispatch.OWNER, id=dispatch.OWNER_ID)
        event = dict(action="created", repository=dict(id=dispatch.REPO_ID, full_name=dispatch.REPO),
                     sender=own, issue=dict(id=dispatch.ISSUE_ID, number=57, locked=True),
                     comment=dict(id=42, user=own, author_association="OWNER",
                                  created_at=NOW.isoformat(), updated_at=NOW.isoformat(),
                                  body=f"/apart-seo reconcile {DAY} 3 " + "1" * 64))
        env = dict(GITHUB_REPOSITORY=dispatch.REPO, GITHUB_REF="refs/heads/main",
                   GITHUB_EVENT_NAME="issue_comment", GITHUB_ACTOR=dispatch.OWNER,
                   GITHUB_RUN_ATTEMPT="1", GITHUB_WORKFLOW_REF=dispatch.RECONCILE_REF,
                   GITHUB_SHA=SHA, GITHUB_WORKFLOW_SHA=SHA, GITHUB_RUN_ID="100")
        self.assertEqual(dispatch.command(env, "reconcile", now=NOW, event=event)["round"], 3)
        for bad in (dict(GITHUB_ACTOR="other"), dict(GITHUB_WORKFLOW_REF=dispatch.PAID_REF),
                    dict(GITHUB_RUN_ATTEMPT="2"), dict(GITHUB_EVENT_NAME="pull_request")):
            with self.assertRaises(ValueError):
                dispatch.command(dict(env, **bad), "reconcile", now=NOW, event=event)


def load_tests(loader, tests, pattern):
    # The base fixture's original tests are already collected in test_rounds.py.
    suite = loader.loadTestsFromTestCase(ReconcileRows)
    suite.addTest(Sealed("test_reconciliation_seal"))
    suite.addTest(Sealed("test_reconcile_dispatch"))
    return suite
