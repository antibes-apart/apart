"""One-off, read-only Search Console event audit; no recurring or paid requests."""
import json
from calendar import monthrange
from datetime import date
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

from dispatch import OWNER, OWNER_ID, ISSUE, ISSUE_ID, REPO, REPO_ID, PARIS
from evidence import READONLY, SITE_ENDPOINT
from private import Storage, request, valid

# Restrict returned rows to event guides; never persist unrelated search queries.
PAGE_RE = (r"^https://www\.apartantibes\.com/(fr/)?guides/.*"
           r"(carnaval|carnival|citron|lemon|mimosa|violet|violette|"
           r"cannes|festival|rally|naval|mipim|bormes|saint-raphael).*\.html$")


def validate(env, event, now):
    valid(env.get("GITHUB_REPOSITORY") == REPO and env.get("GITHUB_REF") == "refs/heads/main"
          and env.get("GITHUB_EVENT_NAME") == "issue_comment" and env.get("GITHUB_ACTOR") == OWNER
          and env.get("GITHUB_RUN_ATTEMPT") == "1"
          and re.fullmatch(r"[a-f0-9]{40}", env.get("GITHUB_SHA", ""))
          and env.get("GITHUB_WORKFLOW_REF") == REPO + "/.github/workflows/apart-events-gsc.yml@refs/heads/main"
          and env.get("GITHUB_WORKFLOW_SHA") == env["GITHUB_SHA"]
          and re.fullmatch(r"[1-9][0-9]{0,19}", env.get("GITHUB_RUN_ID", "")), "run identity")
    issue, comment = event["issue"], event["comment"]
    valid(event.get("action") == "created" and event["repository"]["id"] == REPO_ID
          and event["repository"]["full_name"] == REPO and issue["id"] == ISSUE_ID
          and issue["number"] == ISSUE and issue.get("locked") is True
          and "pull_request" not in issue and comment.get("author_association") == "OWNER"
          and all(x.get("login") == OWNER and x.get("id") == OWNER_ID
                  for x in (event["sender"], comment["user"]))
          and comment["created_at"] == comment["updated_at"], "owner command")
    sent = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
    day = now.astimezone(PARIS).date()
    valid(sent.utcoffset() == timedelta(0) and sent.astimezone(PARIS).date() == day
          and timedelta(0) <= now.astimezone(timezone.utc) - sent <= timedelta(minutes=20)
          and comment["body"] in {"/apart-events-gsc " + day.isoformat(),
                                     "/apart-events-history " + day.isoformat()}, "command window")
    return day


def history_start(day):
    # Stay inside the Search Console rolling 16-month retention boundary.
    month_index = day.year * 12 + day.month - 1 - 16
    year, month = divmod(month_index, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1])) + timedelta(days=1)


def collect(env, day, http=request, *, history=False):
    data = urlencode(dict(client_id=env["GSC_OAUTH_CLIENT_ID"],
                          client_secret=env["GSC_OAUTH_CLIENT_SECRET"],
                          refresh_token=env["GSC_OAUTH_REFRESH_TOKEN"],
                          grant_type="refresh_token", scope=READONLY)).encode()
    grant = http("https://oauth2.googleapis.com/token", {"Content-Type": "application/x-www-form-urlencoded"}, data)
    valid(grant.get("scope", "").split() == [READONLY] and grant.get("token_type", "").lower() == "bearer"
          and re.fullmatch(r"[!-~]+", grant.get("access_token", "")), "read-only scope")
    headers = {"Authorization": "Bearer " + grant["access_token"], "Content-Type": "application/json"}
    out = {}
    for days in (("history",) if history else (7, 28, 90)):
        start = history_start(day) if history else day - timedelta(days=days + 3)
        end = day - timedelta(days=4)
        window = {"startDate": start.isoformat(), "endDate": end.isoformat(), "type": "web",
                  "dataState": "final", "rowLimit": 250}
        tables = {}
        for dims in (["query", "page", "country", "device"], ["page", "device"], ["page", "country"]):
            body = dict(window, dimensions=dims, dimensionFilterGroups=[{
                "filters": [{"dimension": "page", "operator": "includingRegex", "expression": PAGE_RE}]}])
            res = http(SITE_ENDPOINT + "/searchAnalytics/query", headers, json.dumps(body).encode())
            rows = res.get("rows", [])
            valid(isinstance(rows, list) and len(rows) <= 250 and "error" not in res, "rows")
            clean = []
            for row in rows:
                keys = row["keys"]
                valid(len(keys) == len(dims) and all(isinstance(k, str) for k in keys), "dimensions")
                clean.append(dict(keys=keys, clicks=int(row["clicks"]), impressions=int(row["impressions"]),
                                  ctr=float(row["ctr"]), position=float(row["position"])))
            tables[",".join(dims)] = {"rows": clean, "possibly_truncated": len(rows) == 250}
        out[str(days)] = dict(period=window, tables=tables)
    return out


def main():
    env = os.environ
    raw = Path(env["GITHUB_EVENT_PATH"]).read_bytes()
    valid(len(raw) <= 250000, "event size")
    day = validate(env, json.loads(raw), datetime.now(timezone.utc))
    # Verify the running workflow is the expected first attempt on the exact main commit.
    run = request(f"https://api.github.com/repos/{REPO}/actions/runs/{env['GITHUB_RUN_ID']}",
                  {"Authorization": "Bearer " + env["GITHUB_TOKEN"]})
    valid(run["id"] == int(env["GITHUB_RUN_ID"]) and run["run_attempt"] == 1
          and run["head_sha"] == env["GITHUB_SHA"] and run["head_branch"] == "main"
          and run["event"] == "issue_comment" and run["actor"]["login"] == OWNER
          and run["path"] == ".github/workflows/apart-events-gsc.yml"
          and run["status"] == "in_progress", "workflow identity")
    store = Storage(env["SEO_OPS_STORAGE_TOKEN"])
    history = json.loads(raw)["comment"]["body"].startswith("/apart-events-history ")
    result = collect(env, day, history=history)
    filename = "events-gsc-history.json" if history else "events-gsc-audit.json"
    store.put(f"reports/apart/{day}/{filename}",
              {"schema": "apart-events-gsc/1", "run": env["GITHUB_RUN_ID"],
               "commit": env["GITHUB_SHA"], "windows": result})
    print("Private event GSC audit stored and verified.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Never log credentials, queries or raw provider errors.
        raise SystemExit("Event GSC audit failed; inspect configuration and private receipt.") from None
