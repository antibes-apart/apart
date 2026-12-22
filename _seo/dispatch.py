"""Validate the existing GitHub connector's explicit, independently selected stage command."""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = "antibes-apart/apart"
REPO_ID = 996034391
OWNER = "antibes-apart"
OWNER_ID = 214817199
ISSUE = 57
ISSUE_ID = 7150620741
PARIS = ZoneInfo("Europe/Paris")
GSC_REF = REPO + "/.github/workflows/apart-seo-gsc.yml@refs/heads/main"
PAID_REF = REPO + "/.github/workflows/apart-seo-research.yml@refs/heads/main"
RECONCILE_REF = REPO + "/.github/workflows/apart-seo-reconcile.yml@refs/heads/main"
ID = re.compile(r"[1-9][0-9]{0,19}", re.ASCII)
SHA = re.compile(r"[a-f0-9]{40}", re.ASCII)
DIGEST = re.compile(r"[a-f0-9]{64}", re.ASCII)


def require(condition):
    if not condition:
        raise ValueError("unverified Apart operator command")


def owner(value):
    return (
        isinstance(value, dict)
        and value.get("login") == OWNER
        and value.get("id") == OWNER_ID
    )


def command(env, stage, *, now=None, event=None):
    now = now or datetime.now(timezone.utc)
    require(
        stage in {"gsc", "research", "reconcile"}
        and env.get("GITHUB_REPOSITORY") == REPO
        and env.get("GITHUB_REF") == "refs/heads/main"
        and env.get("GITHUB_EVENT_NAME") == "issue_comment"
        and env.get("GITHUB_ACTOR") == OWNER
        and env.get("GITHUB_RUN_ATTEMPT") == "1"
        and env.get("GITHUB_WORKFLOW_REF") == {"gsc": GSC_REF, "research": PAID_REF, "reconcile": RECONCILE_REF}.get(stage)
        and SHA.fullmatch(env.get("GITHUB_SHA", ""))
        and env.get("GITHUB_WORKFLOW_SHA") == env["GITHUB_SHA"]
        and ID.fullmatch(env.get("GITHUB_RUN_ID", ""))
    )
    if event is None:
        with Path(env["GITHUB_EVENT_PATH"]).open("rb") as f:
            raw = f.read(250001)
        require(len(raw) <= 250000)
        event = json.loads(raw)
    issue = event["issue"]
    comment = event["comment"]
    require(
        event["action"] == "created"
        and event["repository"]["id"] == REPO_ID
        and event["repository"]["full_name"] == REPO
        and owner(event["sender"])
        and owner(comment["user"])
        and issue["id"] == ISSUE_ID
        and issue["number"] == ISSUE
        and issue.get("locked") is True
        and "pull_request" not in issue
        and comment.get("author_association") == "OWNER"
        and ID.fullmatch(str(comment["id"]))
        and comment["created_at"] == comment["updated_at"]
    )
    sent = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
    day = now.astimezone(PARIS).date()
    require(
        sent.utcoffset() == timedelta(0)
        and sent.astimezone(PARIS).date() == day
        and timedelta(0) <= now.astimezone(timezone.utc) - sent <= timedelta(minutes=20)
        and isinstance(comment.get("body"), str)
        and len(comment["body"]) <= 200
    )
    words = comment["body"].split(" ")
    require(
        len(words) in {"gsc": (3,), "research": (5, 6), "reconcile": (5,)}[stage]
        and words[:2] == ["/apart-seo", stage]
        and (stage == "reconcile" or words[2] == day.isoformat())
    )
    result = {"cycle": words[2], "date": day.isoformat(), "comment": comment["id"]}
    if stage == "reconcile":
        from datetime import date

        cycle = date.fromisoformat(words[2])
        require(cycle.isoformat() == words[2] and 0 <= (day - cycle).days <= 28
                and words[3] in ("1", "2", "3") and DIGEST.fullmatch(words[4]))
        result["round"] = int(words[3])
        result["source_receipt_sha256"] = words[4]
    if stage == "research":
        require(SHA.fullmatch(words[3]) and DIGEST.fullmatch(words[4]))
        result["plan_commit"], result["plan_sha256"] = words[3:5]
        if len(words) == 6:
            require(words[5] in ("1", "2", "3"))
            result["round"] = int(words[5])
    return result
