"""Synthetic event -> production entry point -> fake HTTP boundary."""

import base64
import io
import tarfile
import zipfile
from functools import lru_cache
from hashlib import sha256
import json
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs

import deployment
import dispatch as d
import evidence
import paid
import private
import run

NOW = datetime(2026, 12, 21, 9, tzinfo=timezone.utc)
DAY = NOW.date().isoformat()
G = f"reports/apart/{DAY}/"
P = f"paid-research/apart/{DAY}/"
SHA = "a" * 40


@lru_cache(maxsize=1)
def rendered_fixture():
    pages = evidence.inventory(NOW.date())
    files = {url.removeprefix(deployment.SITE) or "index.html":
             (deployment.ROOT / (url.removeprefix(deployment.SITE) or "index.html")).read_bytes()
             for url in pages}
    files = {name: body + b"\n<!-- synthetic built artifact -->\n" for name, body in files.items()}
    files["sitemap.xml"] = (deployment.ROOT / "sitemap.xml").read_bytes()
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        for path, body in files.items():
            info = tarfile.TarInfo("./" + path)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    zipped = io.BytesIO()
    with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("artifact.tar", archive.getvalue())
    return files, zipped.getvalue()


class Harness(unittest.TestCase):
    def setUp(self):
        self.files = {}
        self.posts = 0
        self.mode = ""
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        for target, stub in [
            ("private.Storage.api", self.api),
            ("run.request", self.github),
            ("deployment.request", self.pages),
            ("deployment.public_bytes", self.origin),
            ("deployment.artifact_download", self.download),
            ("evidence.request", self.google),
            ("paid.request", self.vendor),
            ("socket.socket.connect", AssertionError("network forbidden")),
        ]:
            ctx = patch(target, side_effect=stub)
            ctx.start()
            self.addCleanup(ctx.stop)

    def api(self, path, body=None, expected=200):
        if not path:
            return dict(
                full_name=private.STORAGE,
                private=True,
                visibility="private",
                default_branch="main",
                archived=False,
            )
        path = path.removeprefix("/contents/")
        if body:
            if path in self.files or "sha" in body:
                if path.startswith("deployments/"):
                    raise HTTPError(path, 422, "create-only conflict", {}, None)
                raise FileExistsError
            self.assertEqual(expected, 201)
            commit = f"{len(self.files) + 1:040x}"
            self.files[path] = (commit, body["content"])
            return dict(commit=dict(sha=commit))
        name, sep, ref = path.partition("?ref=")
        if name.startswith("deployments/") and name not in self.files:
            raise HTTPError(path, 404, "missing", {}, None)
        commit, data = self.files[name]
        if sep:
            self.assertEqual(ref, commit)
        return dict(
            path=name,
            type="file",
            encoding="base64",
            size=len(base64.b64decode(data)),
            content=data,
        )

    def read(self, name):
        return json.loads(base64.b64decode(self.files[name][1]))

    def pages(self, url, headers):
        if url.endswith("/jobs"):
            return dict(
                jobs=[
                    dict(
                        name=name,
                        id=123 if name == "build" else 124,
                        started_at=NOW.isoformat(), completed_at=NOW.isoformat(),
                        run_id=3,
                        run_attempt=1,
                        head_sha=SHA,
                        conclusion="failure" if self.mode == "deploy" else "success",
                    ) for name in ("build", "deploy")
                ]
            )
        if "/artifacts?" in url:
            if self.mode == "artifact-deleted":
                return dict(artifacts=[])
            body = rendered_fixture()[1]
            return dict(artifacts=[dict(id=4, name="github-pages", size_in_bytes=len(body),
              digest="sha256:" + ("0"*64 if self.mode == "badartifact" else sha256(body).hexdigest()),
              created_at=NOW.isoformat(), expired=self.mode == "expired",
              workflow_run=dict(id=3, repository_id=d.REPO_ID,
              head_repository_id=d.REPO_ID, head_branch="main", head_sha=("b"*40 if self.mode == "wrongartifactcommit" else SHA)))])
        return dict(
            workflow_runs=[
                dict(
                    id=3,
                    run_attempt=1,
                    repository=dict(id=d.REPO_ID),
                    event="dynamic",
                    workflow_id=deployment.PAGES,
                    path="dynamic/pages/pages-build-deployment",
                    head_sha=SHA,
                    head_branch="main",
                    status="completed",
                    conclusion="success",
                )
            ]
        )

    def download(self, item, headers):
        self.assertFalse(item["expired"])
        return rendered_fixture()[1]

    def origin(self, url):
        if self.mode in ("403", "404"):
            raise HTTPError(url, int(self.mode), "blocked", {}, None)
        if self.mode == "wrong":
            return b'<link rel="canonical" href="https://invalid.example/">'
        if self.mode == "origin-timeout":
            raise TimeoutError
        return rendered_fixture()[0][url.removeprefix(deployment.SITE) or "index.html"]

    def github(self, url, headers):
        n = int(url.split("/")[-1])
        stage = "gsc" if n == 1 else "research"
        return dict(
            id=n,
            run_attempt=2 if self.mode == "rerun" and n == 1 else 1,
            repository=dict(id=d.REPO_ID),
            event="issue_comment",
            actor=dict(login=d.OWNER),
            head_sha=SHA,
            head_branch="main",
            conclusion="success",
            path=f".github/workflows/apart-seo-{stage}.yml",
            status="completed"
            if self.paid and n < getattr(self, "active", 2)
            else "in_progress",
            updated_at=NOW.isoformat(),
            run_started_at=NOW.isoformat(),
        )

    def google(self, url, headers, body=None):
        if self.mode == "denied":
            raise PermissionError
        if url.endswith("/token"):
            self.assertEqual(
                headers["Content-Type"], "application/x-www-form-urlencoded"
            )
            self.assertEqual(
                parse_qs(body.decode())["scope"],
                ["https://www.googleapis.com/auth/webmasters.readonly"],
            )
            return dict(
                access_token="fake", token_type="Bearer", scope=evidence.READONLY
            )
        self.assertEqual(
            url,
            "https://www.googleapis.com/webmasters/v3/sites/https%3A%2F%2Fwww.apartantibes.com%2F/searchAnalytics/query",
        )
        self.assertEqual(
            headers,
            {"Authorization": "Bearer fake", "Content-Type": "application/json"},
        )
        self.assertEqual(json.loads(body)["type"], "web")
        self.assertEqual(json.loads(body)["dataState"], "final")
        if json.loads(body)["dimensions"] == ["page"]:
            return dict(responseAggregationType="byPage")
        if self.mode == "observed" and json.loads(body)["dimensions"] == [
            "query",
            "page",
            "country",
        ]:
            return {
                "rows": [
                    dict(
                        keys=[
                            "synthetic observation",
                            "https://www.apartantibes.com/",
                            "gbr",
                        ],
                        impressions=10,
                        clicks=0,
                        ctr=0,
                        position=8,
                    )
                ]
            }
        return {}

    def vendor(self, url, headers, body=None):
        if url.endswith("/user_data"):
            return dict(
                status_code=20000,
                cost=0,
                tasks=[
                    dict(
                        status_code=20000, cost=0, result=[dict(money=dict(balance=1))]
                    )
                ],
            )
        self.assertEqual(url, paid.ENDPOINT)
        self.posts += 1
        if self.mode == "timeout":
            raise TimeoutError
        (task,) = json.loads(body)
        cost = Decimal("0.02" if self.mode == "over" else "0.01212")
        result = dict(
            se_type="google",
            seed_keywords=task["keywords"],
            location_code=task["location_code"],
            language_code=task["language_code"],
            offset=0,
            items_count=1,
            items=[dict(keyword="synthetic discovery")],
        )
        return dict(
            status_code=20000,
            tasks_count=1,
            tasks_error=0,
            cost=cost,
            tasks=[dict(status_code=20000, cost=cost, result_count=1, result=[result])],
        )

    def launch(self, stage="gsc", suffix="", changes=None, locked=True, cli=False):
        self.paid = stage == "research"
        owner = dict(login=d.OWNER, id=d.OWNER_ID)
        event = dict(
            action="created",
            sender=owner,
            repository=dict(id=d.REPO_ID, full_name=d.REPO),
            issue=dict(number=57, id=7150620741, locked=locked),
            comment=dict(
                id=42,
                user=owner,
                author_association="OWNER",
                created_at=NOW.isoformat(),
                updated_at=NOW.isoformat(),
                body=f"/apart-seo {stage} {DAY}" + suffix,
            ),
        )
        file = Path(
            (changes or {}).get("GITHUB_EVENT_PATH", Path(self.temp.name) / "event")
        )
        file.write_text(json.dumps(event))
        env = dict(
            GITHUB_REPOSITORY=d.REPO,
            GITHUB_SHA=SHA,
            GITHUB_WORKFLOW_SHA=SHA,
            GITHUB_EVENT_NAME="issue_comment",
            GITHUB_RUN_ATTEMPT="1",
            GITHUB_ACTOR=d.OWNER,
            GITHUB_REF="refs/heads/main",
            GITHUB_EVENT_PATH=str(file),
            GITHUB_WORKFLOW_REF=d.PAID_REF if self.paid else d.GSC_REF,
            GITHUB_RUN_ID="2" if self.paid else "1",
            GITHUB_TOKEN="fake",
            SEO_OPS_STORAGE_TOKEN="fake",
            GSC_OAUTH_CLIENT_ID="fake",
            GSC_OAUTH_CLIENT_SECRET="fake",
            GSC_OAUTH_REFRESH_TOKEN="fake",
            DATAFORSEO_LOGIN="fake",
            DATAFORSEO_PASSWORD="fake",
        )
        if cli:
            return run.main(["_seo/run.py", stage], env | (changes or {}), NOW)
        run.run(stage, env | (changes or {}), NOW)

    def prepare(self, mode=""):
        self.launch()
        data = self.read(G + "evidence.json")["data"]
        self.assertTrue(data["sparse"])
        url = next(
            p["url"]
            for p in data["proposals"]
            if data["pages"][p["url"]]["language"] == "en"
        )
        row = dict(
            seed="synthetic selection",
            url=url,
            language="en",
            market="GB",
            reason="Synthetic review justification",
            context_source=next(iter(data["pages"][url]["sources"])),
        )
        gsc = self.files[G + "receipt.json"]
        pin = private.receipt("receipt.json", gsc[0], base64.b64decode(gsc[1]))
        if mode == "tamper":
            pin["sha256"] = "0" * 64
        if mode == "locale":
            row["market"] = "FR"
        plan = dict(
            schema="apart-plan/1",
            cycle=DAY,
            gsc_receipt=pin,
            cap_micro_usd=500000,
            reviewed_utc=NOW.isoformat(),
            selections=[row, row] if mode == "duplicate" else [row],
            quote=dict(
                endpoint=paid.ENDPOINT,
                base_micro_usd=12000,
                per_result_micro_usd=120,
                limit=20,
            ),
        )
        price = dict(
            schema="apart-price/1",
            currency="USD",
            source="https://dataforseo.com/pricing/dataforseo-labs/dataforseo-google-api",
            observed_utc=NOW.isoformat() if mode != "stale" else "2026-12-21T02:59:00Z",
            quote=dict(plan["quote"]),
        )
        if mode == "rate":
            price["quote"]["per_result_micro_usd"] = 121
        plan["price_pin"] = private.Storage("fake").put(
            f"budget/apart/{DAY}/price.json", price
        )
        if mode == "price_digest":
            plan["price_pin"]["sha256"] = "0" * 64
        plan["deployment"] = dict(
            run=3, attempt=2 if mode == "attempt" else 1, commit=SHA
        )
        planpin = private.Storage("fake").put(P + "plan.json", plan)
        return " " + planpin["storage_commit"] + " " + planpin["sha256"]


class Cycle(Harness):
    def test_roundtrip(self):
        suffix = self.prepare()
        with self.assertRaises(FileExistsError):
            self.launch()
        self.launch("research", suffix)
        result = self.read(P + "result.json")
        self.assertEqual(result["actual_micro_usd"], 12120)
        self.assertTrue(result["results"][0]["rows"][0]["new_to_sample"])
        self.assertEqual(self.read(P + "receipt.json")["status"], "SETTLED")
        with self.assertRaises(FileExistsError):
            self.launch("research", suffix)
        self.assertEqual(self.posts, 1)

    def test_guards(self):
        for changes in (
            dict(GITHUB_ACTOR="other"),
            dict(GITHUB_RUN_ATTEMPT="2"),
            dict(GITHUB_WORKFLOW_SHA="b" * 40),
            dict(GITHUB_EVENT_NAME="pull_request"),
            dict(GITHUB_REPOSITORY="other"),
        ):
            with self.assertRaises(ValueError):
                self.launch(changes=changes)
        with self.assertRaises(ValueError):
            self.launch(locked=False)
        with self.assertRaises(ValueError):
            self.launch(suffix="\nextra")
        self.assertFalse(self.files)

    def test_invalid_plan(self):
        for mode in ("tamper", "duplicate", "locale"):
            self.files.clear()
            suffix = self.prepare(mode)
            with self.assertRaises(ValueError):
                self.launch("research", suffix)
            self.assertNotIn(P + "claim.json", self.files)
        self.assertEqual(self.posts, 0)

    def test_unknown_and_over(self):
        for mode, status in (("timeout", "UNCERTAIN"), ("over", "OVER_QUOTE")):
            self.files.clear()
            self.mode = mode
            suffix = self.prepare()
            with self.assertRaises((TimeoutError, ValueError)):
                self.launch("research", suffix)
            self.assertEqual(self.read(P + "receipt.json")["status"], status)
            with self.assertRaises(FileExistsError):
                self.launch("research", suffix)
        self.assertEqual(self.posts, 2)

    def test_corrupt_readback(self):
        with (
            patch.object(private.Storage, "read", return_value=b"changed"),
            self.assertRaises(ValueError),
        ):
            self.launch()
        self.assertNotIn(G + "receipt.json", self.files)

    def test_observed_intent(self):
        self.mode = "observed"
        self.launch()
        data = self.read(G + "evidence.json")["data"]
        first = data["proposals"][0]
        self.assertTrue(first["review_priority"])
        self.assertEqual(data["pages"][first["url"]]["owner"], "home")
        self.assertEqual(first["country"], "gbr")

    def test_bad_digest_or_source_rerun(self):
        suffix = self.prepare()
        with self.assertRaises(ValueError):
            self.launch("research", suffix[:-64] + "0" * 64)
        self.mode = "rerun"
        with self.assertRaises(ValueError):
            self.launch("research", suffix)
        self.assertNotIn(P + "claim.json", self.files)

    def test_workflow_boundaries(self):
        root = Path(__file__).resolve().parents[1]
        for stage in ("gsc", "research"):
            workflow = (
                root / ".github" / "workflows" / f"apart-seo-{stage}.yml"
            ).read_text()
            offline, live = workflow.split("  private:\n")
            self.assertNotIn("secrets.", offline)
            self.assertIn("issue_comment:\n    types: [created]", offline)
            self.assertIn("github.event_name == 'issue_comment'", live)
            self.assertIn(f"github.event.issue.id == {d.ISSUE_ID}", live)
            self.assertIn(f"python3 -B _seo/run.py {stage}\n", live)
            self.assertNotIn("GSC_OAUTH" if stage == "research" else "DATAFORSEO", live)
            for forbidden in (
                "schedule:",
                "workflow_run:",
                "upload-artifact",
                "${{ github.event.comment",
            ):
                self.assertNotIn(forbidden, workflow)

    def test_recover_before_gsc_evidence(self):
        with self.assertRaises(ValueError):
            self.launch(changes={"GSC_OAUTH_CLIENT_ID": ""})
        self.mode = "denied"
        with self.assertRaises(PermissionError):
            self.launch()
        self.assertFalse(self.files)
        self.mode = ""
        self.launch()
        self.assertIn(G + "receipt.json", self.files)

    def test_price_and_deployment_denials(self):
        for mode in (
            "rate",
            "stale",
            "price_digest",
            "attempt",
            "wrong",
            "404",
            "deploy",
            "badartifact",
            "wrongartifactcommit",
            "expired",
        ):
            with self.subTest(mode=mode):
                self.files.clear()
                self.mode = mode
                suffix = self.prepare(mode)
                with self.assertRaises(ValueError):
                    self.launch("research", suffix)
                self.assertNotIn(P + "claim.json", self.files)
                self.assertEqual(self.posts, 0)

    def test_403_requires_deployment(self):
        suffix = self.prepare()
        self.mode = "403"
        self.launch("research", suffix)
        self.assertEqual(
            list(
                self.read(P + "result.json")["identity"]["deployment"][
                    "checked"
                ].values()
            ),
            ["artifact-verified-origin-403"],
        )

    def test_expired_render_proof_and_origin_timeout(self):
        for mode in ("expired", "artifact-deleted", "origin-timeout"):
            with self.subTest(mode=mode):
                self.mode = ""
                self.files.clear()
                suffix = self.prepare()
                proof = dict(run=3, attempt=1, commit=SHA)
                build = dict(id=123, started_at=NOW.isoformat(), completed_at=NOW.isoformat())
                item = self.pages("/artifacts?", {})["artifacts"][0]
                manifest = deployment.render_manifest(rendered_fixture()[1], item, proof, build, evidence.inventory(NOW.date()))
                private.Storage("fake").put(deployment.proof_path(proof), manifest)
                self.mode = mode
                self.launch("research", suffix)
                identity = self.read(P + "result.json")["identity"]["deployment"]
                self.assertEqual(list(identity["checked"].values()),
                    ["artifact-verified-origin-timeout" if mode == "origin-timeout" else "origin"])
                self.assertEqual(identity["artifact"], manifest["artifact"])

    def test_stored_render_wrong_commit_fails_before_claim(self):
        suffix = self.prepare()
        proof = dict(run=3, attempt=1, commit=SHA)
        build = dict(id=123, started_at=NOW.isoformat(), completed_at=NOW.isoformat())
        item = self.pages("/artifacts?", {})["artifacts"][0]
        manifest = deployment.render_manifest(rendered_fixture()[1], item, proof, build, evidence.inventory(NOW.date()))
        manifest["deployment"] = dict(proof, commit="b"*40)
        private.Storage("fake").put(deployment.proof_path(proof), manifest)
        self.mode = "expired"
        with self.assertRaises(ValueError):
            self.launch("research", suffix)
        self.assertNotIn(P + "claim.json", self.files)
        self.assertEqual(self.posts, 0)

    def test_site_export(self):
        root = deployment.ROOT
        self.assertFalse((root / ".nojekyll").exists())
        self.assertNotIn("_seo", (root / "_config.yml").read_text())
        archived = subprocess.check_output(
            ["git", "archive", "--format=zip", "HEAD", "_seo"], cwd=root
        )
        import io
        import zipfile

        with zipfile.ZipFile(io.BytesIO(archived)) as site:
            self.assertEqual(site.namelist(), [])

    def test_sanitized_cli(self):
        def halt(phase, status=""):
            return f"Apart GSC halted [{phase}]{status}. Check private receipts before further action."

        sensitive = "https://example.invalid/private?token=secret\n::warning::payload"

        def failure(code):
            return HTTPError(sensitive, code, sensitive, {}, None)

        self.assertEqual(self.launch(cli=True, locked=False), halt("command"))
        with patch("run.request", side_effect=failure(403)):
            self.assertEqual(self.launch(cli=True), halt("run-identity", " HTTP 4xx"))
        with patch("private.Storage.api", side_effect=failure(503)):
            self.assertEqual(self.launch(cli=True), halt("storage-access", " HTTP 5xx"))
        self.assertEqual(
            self.launch(cli=True, changes={"GSC_OAUTH_CLIENT_ID": ""}),
            halt("configuration"),
        )
        with patch("evidence.request", side_effect=failure(400)):
            self.assertEqual(self.launch(cli=True), halt("oauth", " HTTP 4xx"))
        with patch("evidence.inventory", side_effect=ValueError(sensitive)):
            self.assertEqual(self.launch(cli=True), halt("inventory"))
        with patch(
            "evidence.request",
            side_effect=[
                {
                    "access_token": "fake",
                    "token_type": "Bearer",
                    "scope": evidence.READONLY,
                },
                failure(403),
                failure(404),
            ],
        ):
            self.assertEqual(
                self.launch(cli=True),
                halt("analytics-query-page-country", " HTTP 403 property-check 404"),
            )
        self.assertFalse(self.files)
        with patch("private.Storage.put", side_effect=[{}, {}, failure(422)]):
            self.assertEqual(
                self.launch(cli=True), halt("receipt-write-verify", " HTTP 4xx")
            )
        self.assertIsNone(self.launch(cli=True))
        self.assertEqual(self.launch(cli=True), halt("evidence-write-verify"))

    def test_cli_unknown_and_paid_stay_generic(self):
        generic = "Apart research halted. Check private claims and receipts before any further action."

        def unexpected(stage, env, now, mark):
            mark("untrusted input")
            raise ValueError("private data")

        with patch("run.run", side_effect=unexpected):
            self.assertEqual(self.launch(cli=True), generic)
        self.assertEqual(self.launch("research", cli=True), generic)

    def test_script_rejects_without_traceback(self):
        import sys

        rejected = subprocess.run(
            [sys.executable, "-B", "_seo/run.py", "gsc"],
            cwd=deployment.ROOT,
            env={"GITHUB_ACTOR": "untrusted"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(rejected.returncode, 1)
        self.assertEqual(rejected.stdout, "")
        self.assertEqual(
            rejected.stderr,
            "Apart GSC halted [command]. Check private receipts before further action.\n",
        )

    def test_analytics_diagnosis(self):
        grant = dict(access_token="fake", scope=evidence.READONLY, token_type="Bearer")
        sensitive = "private\n::warning::injected"
        for index, (dims, phase) in enumerate(evidence.QUERIES.items()):
            for code, expected in [
                (400, "400"),
                (401, "401"),
                (403, "403"),
                (404, "404"),
                (429, "429"),
                (418, "4xx"),
                (503, "5xx"),
            ]:
                with self.subTest(phase=phase, code=code):
                    sequence = (
                        [grant]
                        + [{}] * index
                        + [HTTPError(sensitive, code, sensitive, {}, None)]
                    )
                    probe = code in (400, 401, 403, 404)
                    if probe:
                        sequence.append(
                            dict(siteUrl=evidence.SITE, permissionLevel="siteFullUser")
                        )
                    with patch("evidence.request", side_effect=sequence) as transport:
                        result = self.launch(cli=True)
                    suffix = " property-check verified" if probe else ""
                    self.assertEqual(
                        result,
                        f"Apart GSC halted [{phase}] HTTP {expected}{suffix}. Check private receipts before further action.",
                    )
                    self.assertEqual(transport.call_count, len(sequence))
                    args = transport.call_args_list[index + 1].args
                    self.assertEqual(json.loads(args[2])["dimensions"], dims.split(","))
                    if probe:
                        self.assertEqual(
                            transport.call_args.args, (evidence.SITE_ENDPOINT, args[1])
                        )
        self.assertFalse(self.files)

    def test_scope_and_property_boundaries(self):
        for scope in ("", "other", evidence.READONLY + " other"):
            with patch(
                "evidence.request",
                return_value=dict(
                    access_token="fake", token_type="Bearer", scope=scope
                ),
            ) as calls:
                self.assertIn("[oauth-scope]", self.launch(cli=True))
                self.assertEqual(calls.call_count, 1)
        for url, permission, expected in [
            (evidence.SITE, "siteRestrictedUser", "restricted"),
            (evidence.SITE, "siteUnverifiedUser", "unverified"),
            (evidence.SITE, "secret", "unconfirmed"),
            ("wrong", "siteOwner", "unconfirmed"),
        ]:
            with patch(
                "evidence.request",
                return_value=dict(siteUrl=url, permissionLevel=permission),
            ):
                self.assertEqual(evidence.property_check({}), expected)
        self.assertFalse(self.files)
