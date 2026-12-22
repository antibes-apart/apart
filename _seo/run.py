"""The only live entry point. Never emit raw exceptions or provider data."""

import os
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError

from deployment import deployment
from dispatch import ID, OWNER, REPO, REPO_ID, command
from evidence import GOOGLE_HTTP, QUERIES, collect
from paid import compile_batch, execute
from private import Storage, request, valid
from rounds import check_price, execute_round, pinned, read_plan


def verify_run(env, identity, stage, status):
    run = identity["run"]
    valid(
        ID.fullmatch(run)
        and identity["attempt"] == 1
        and identity["commit"] == env["GITHUB_SHA"],
        "source",
    )
    info = request(
        f"https://api.github.com/repos/{REPO}/actions/runs/{run}",
        {"Authorization": "Bearer " + env["GITHUB_TOKEN"]},
    )
    valid(
        info["id"] == int(run)
        and info["run_attempt"] == 1
        and info["repository"]["id"] == REPO_ID
        and info["event"] == "issue_comment"
        and info["actor"]["login"] == OWNER
        and info["head_sha"] == identity["commit"]
        and info["head_branch"] == "main"
        and info["path"] == f".github/workflows/apart-seo-{stage}.yml"
        and info["status"] == status
        and (status != "completed" or info["conclusion"] == "success"),
        "run",
    )
    return info


def run(stage, env, now, mark=lambda *_: None):
    mark("command")
    cmd = command(env, stage, now=now)
    cycle = cmd["cycle"]
    identity = dict(
        schema="apart/1",
        **cmd,
        run=env["GITHUB_RUN_ID"],
        attempt=1,
        commit=env["GITHUB_SHA"],
    )
    mark("run-identity")
    verify_run(env, identity, stage, "in_progress")
    mark("storage-access")
    store = Storage(env["SEO_OPS_STORAGE_TOKEN"])
    reports = f"reports/apart/{cycle}/"
    paid = f"paid-research/apart/{cycle}/"
    if stage == "gsc":
        mark("configuration")
        valid(
            all(
                env[name].strip()
                for name in (
                    "GSC_OAUTH_CLIENT_ID",
                    "GSC_OAUTH_CLIENT_SECRET",
                    "GSC_OAUTH_REFRESH_TOKEN",
                )
            ),
            "config",
        )
        # The verified evidence write itself is the create-only GSC claim.
        data, totals = collect(env, datetime.fromisoformat(cycle).date(), mark)
        mark("evidence-write-verify")
        pin = store.put(reports + "evidence.json", dict(identity=identity, data=data))
        mark("page-write-verify")
        page_pin = store.put(reports + "page-only.json", dict(identity=identity, data=totals))
        mark("receipt-write-verify")
        store.put(reports + "receipt.json", dict(identity=identity, evidence=pin, page_only=page_pin))
        return
    plan = read_plan(store, paid, identity)
    rec = pinned(store, reports + "receipt.json", plan["gsc_receipt"])
    source = rec["identity"]
    valid(source["cycle"] == cycle and source["schema"] == "apart/1", "source cycle")
    verify_run(env, source, "gsc", "completed")
    report = pinned(store, reports + "evidence.json", rec["evidence"])
    valid(report["identity"] == source, "source identity")
    check_price(store, identity, plan, now)
    expanded = "round" in identity
    tasks = compile_batch(plan, report["data"], now, expanded=expanded)
    identity["price_pin"] = plan["price_pin"]
    identity["deployment"] = deployment(
        env, plan, report["data"], datetime.fromisoformat(cycle).date(), store
    )
    if expanded:
        execute_round(
            store, paid, identity, plan, tasks, report["data"], env, verify_run
        )
    else:
        execute(store, paid, identity, tasks, report["data"], env)


# Only these constants may cross the GSC process boundary on failure.
GSC_PHASES = frozenset(
    {
        "command",
        "run-identity",
        "storage-access",
        "configuration",
        "oauth",
        "inventory",
        "oauth-scope",
        "oauth-token",
        *QUERIES.values(),
        "analytics-page",
        "page-write-verify",
        "proposals",
        "evidence-write-verify",
        "receipt-write-verify",
    }
)


def main(argv, env, now):
    phase = None

    access = None

    def mark(label, check=None):
        nonlocal phase, access
        phase, access = label, check

    try:
        run(argv[1], env, now, mark)
    except Exception as error:
        if argv[1:2] == ["gsc"] and type(phase) is str and phase in GSC_PHASES:
            status = ""
            if (
                isinstance(error, HTTPError)
                and type(error.code) is int
                and 300 <= error.code < 600
            ):
                status = f" HTTP {error.code // 100}xx"
                if phase in QUERIES.values() and error.code in GOOGLE_HTTP:
                    status = " HTTP " + GOOGLE_HTTP[error.code]
                    if type(access) is str and access in {
                        "verified",
                        "restricted",
                        "unverified",
                        "unconfirmed",
                        *GOOGLE_HTTP.values(),
                    }:
                        status += " property-check " + access
            return f"Apart GSC halted [{phase}]{status}. Check private receipts before further action."
        return "Apart research halted. Check private claims and receipts before any further action."
    return None


if __name__ == "__main__":
    sys.exit(main(sys.argv, os.environ, datetime.now(timezone.utc)))
