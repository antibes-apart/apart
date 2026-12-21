"""The only live entry point. Never emit raw exceptions or provider data."""

import os
import sys
from datetime import datetime, timezone

from dispatch import ID, OWNER, REPO, REPO_ID, command
from evidence import collect
from paid import execute
from private import Storage, decode, receipt, request, valid


def pinned(store, path, pin):
    raw = store.read(path, pin["storage_commit"])
    valid(receipt(path.split("/")[-1], pin["storage_commit"], raw) == pin, "receipt")
    return decode(raw)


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


def run(stage, env, now):
    cmd = command(env, stage, now=now)
    cycle = cmd["cycle"]
    identity = dict(
        schema="apart/1",
        **cmd,
        run=env["GITHUB_RUN_ID"],
        attempt=1,
        commit=env["GITHUB_SHA"],
    )
    verify_run(env, identity, stage, "in_progress")
    store = Storage(env["SEO_OPS_STORAGE_TOKEN"])
    reports = f"reports/apart/{cycle}/"
    paid = f"paid-research/apart/{cycle}/"
    if stage == "gsc":
        store.put(reports + "claim.json", identity)
        data = collect(env, datetime.fromisoformat(cycle).date())
        pin = store.put(reports + "evidence.json", dict(identity=identity, data=data))
        store.put(reports + "receipt.json", dict(identity=identity, evidence=pin))
        return
    raw = store.read(paid + "plan.json", cmd["plan_commit"])
    valid(
        receipt("plan.json", cmd["plan_commit"], raw)["sha256"] == cmd["plan_sha256"],
        "plan",
    )
    plan = decode(raw)
    valid(plan["schema"] == "apart-plan/1" and plan["cycle"] == cycle, "plan cycle")
    rec = pinned(store, reports + "receipt.json", plan["gsc_receipt"])
    source = rec["identity"]
    valid(source["cycle"] == cycle and source["schema"] == "apart/1", "source cycle")
    verify_run(env, source, "gsc", "completed")
    report = pinned(store, reports + "evidence.json", rec["evidence"])
    valid(report["identity"] == source, "source identity")
    execute(store, paid, identity, plan, report["data"], env, now)


if __name__ == "__main__":
    try:
        run(sys.argv[1], os.environ, datetime.now(timezone.utc))
    except Exception:
        sys.exit(
            "Apart research halted. Check private claims and receipts before any further action."
        )
