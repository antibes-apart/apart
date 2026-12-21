"""The only live entry point. Never emit raw exceptions or provider data."""

import os
import sys
from datetime import datetime, timezone

from deployment import deployment
from dispatch import ID, OWNER, REPO, REPO_ID, command
from evidence import collect
from paid import compile_batch, execute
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
    price_pin = plan["price_pin"]
    valid(price_pin["storage_commit"] != cmd["plan_commit"], "separate price commit")
    price = pinned(store, f"budget/apart/{cycle}/price.json", price_pin)
    observed = datetime.fromisoformat(price["observed_utc"])
    reviewed = datetime.fromisoformat(plan["reviewed_utc"])
    valid(
        price["schema"] == "apart-price/1"
        and price["currency"] == "USD"
        and price["source"]
        == "https://dataforseo.com/pricing/dataforseo-labs/dataforseo-google-api"
        and price["quote"] == plan["quote"]
        and price["observed_utc"].endswith(("+00:00", "Z"))
        and observed <= reviewed <= now
        and (now - observed).total_seconds() <= 21600,
        "price pin",
    )
    tasks = compile_batch(plan, report["data"], now)
    identity["price_pin"] = price_pin
    identity["deployment"] = deployment(
        env, plan, report["data"], datetime.fromisoformat(cycle).date()
    )
    execute(store, paid, identity, tasks, report["data"], env)


if __name__ == "__main__":
    try:
        run(sys.argv[1], os.environ, datetime.now(timezone.utc))
    except Exception:
        sys.exit(
            "Apart research halted. Check private claims and receipts before any further action."
        )
