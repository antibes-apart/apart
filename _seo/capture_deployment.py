"""Free main-only proof capture. No search analytics, provider, or dispatch access."""
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from deployment import ACTIONS, PAGES, durable_manifest, exact_deployment
from dispatch import REPO, REPO_ID
from evidence import inventory
from private import Storage, request, valid


def capture(env, sleep=time.sleep, attempts=40):
    valid(env["GITHUB_EVENT_NAME"] == "push" and env["GITHUB_REPOSITORY"] == REPO
          and env["GITHUB_REPOSITORY_ID"] == str(REPO_ID)
          and env["GITHUB_REF"] == "refs/heads/main" and env["GITHUB_RUN_ATTEMPT"] == "1", "main push only")
    sha = env["GITHUB_SHA"]
    headers = {"Authorization": "Bearer " + env["GITHUB_TOKEN"]}
    for _ in range(attempts):
        ref = request(f"https://api.github.com/repos/{REPO}/git/ref/heads/main", headers)
        if ref["object"]["sha"] != sha:
            return "superseded-main"
        runs = request(f"{ACTIONS}/workflows/{PAGES}/runs?branch=main&per_page=1", headers)["workflow_runs"]
        if runs and runs[0]["head_sha"] == sha and runs[0]["status"] == "completed":
            latest = runs[0]
            valid(latest["conclusion"] == "success", "native Pages not successful")
            expected = dict(run=latest["id"], attempt=latest["run_attempt"], commit=sha)
            proof, headers, build = exact_deployment(env, expected)
            day = datetime.now(ZoneInfo("Europe/Paris")).date()
            durable_manifest(Storage(env["SEO_OPS_STORAGE_TOKEN"]), proof, headers, build, inventory(day))
            return "exact-render-proof-verified"
        sleep(15)
    raise ValueError("native Pages wait exhausted")


if __name__ == "__main__":
    try:
        print(capture(os.environ))
    except Exception:
        raise SystemExit("Free Pages render proof capture failed; review exact deployment") from None
