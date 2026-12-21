"""Require Apart's native Pages deploy, even when the public origin denies access."""

from hashlib import sha256
from urllib.error import HTTPError
from urllib.request import build_opener

from dispatch import REPO, REPO_ID
from evidence import ROOT, SITE, inventory
from private import NoRedirect, request, valid

PAGES = 166215160
ACTIONS = f"https://api.github.com/repos/{REPO}/actions"


def public_bytes(url):
    with build_opener(NoRedirect()).open(url, timeout=15) as response:
        valid(response.status == 200 and response.geturl() == url, "origin")
        body = response.read(2_000_001)
        valid(len(body) <= 2_000_000, "page size")
        return body


def deployment(env, plan, evidence, day):
    sha = env["GITHUB_SHA"]
    headers = {"Authorization": "Bearer " + env["GITHUB_TOKEN"]}
    (latest,) = request(
        f"{ACTIONS}/workflows/{PAGES}/runs?branch=main&per_page=1", headers
    )["workflow_runs"]
    run, attempt = latest["id"], latest["run_attempt"]
    proof = dict(run=run, attempt=attempt, commit=sha)
    valid(
        proof == plan["deployment"]
        and latest["repository"]["id"] == REPO_ID
        and latest["event"] == "dynamic"
        and latest["workflow_id"] == PAGES
        and latest["path"] == "dynamic/pages/pages-build-deployment"
        and latest["head_branch"] == "main"
        and latest["head_sha"] == sha
        and latest["status"] == "completed"
        and latest["conclusion"] == "success",
        "Pages",
    )
    jobs = request(f"{ACTIONS}/runs/{run}/attempts/{attempt}/jobs", headers)["jobs"]
    (deploy,) = [j for j in jobs if j["name"] == "deploy"]
    valid(
        deploy["run_id"] == run
        and deploy["run_attempt"] == attempt
        and deploy["head_sha"] == sha
        and deploy["conclusion"] == "success",
        "Pages deploy",
    )
    # Rebuild source windows and validate self-canonicals from the checkout at the deployed SHA.
    pages = inventory(day)
    checked = {}
    for url in sorted({row["url"] for row in plan["selections"]}):
        valid(
            url in pages
            and pages[url] == evidence["pages"][url]
            and pages[url]["current"],
            "page evidence",
        )
        file = ROOT / (url.removeprefix(SITE) or "index.html")
        valid(file.resolve().is_relative_to(ROOT) and not file.is_symlink(), "file")
        body = file.read_bytes()
        valid(sha256(body).hexdigest() == pages[url]["sha256"], "content")
        try:
            valid(public_bytes(url) == body, "deployed content")
            checked[url] = "origin"
        except HTTPError as error:
            valid(error.code == 403 and error.url == url, "origin unavailable")
            checked[url] = "deployed-file-403"
    return dict(**proof, checked=checked)
