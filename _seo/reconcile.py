"""Owner-only, free ID-list inspection. Never resumes paid research."""
import base64
import hashlib
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError

from dispatch import ID, OWNER, REPO, REPO_ID, command, PARIS
from paid import ENDPOINT, ROUND_QUOTE, cost_micro
from private import Storage, decode, request, valid
from rounds import claim_path, private_bytes

FREE = "https://api.dataforseo.com/v3/dataforseo_labs/id_list"
PROVIDER_PATH = ENDPOINT.removeprefix("https://api.dataforseo.com/")
UUID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.I)


def instant(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    valid(dt.utcoffset() == timedelta(0), "unexpected time zone")
    return dt


def github_instant(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    valid(dt.utcoffset() is not None, "missing GitHub time zone")
    return dt.astimezone(timezone.utc)


def source_window(env, identity, now, mark=lambda *_: None):
    run_id = identity["run"]
    valid(ID.fullmatch(run_id) and identity["attempt"] == 1, "source identity")
    url = f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}"
    headers = {"Authorization": "Bearer " + env["GITHUB_TOKEN"]}
    mark("source-run")
    run = request(url, headers)
    valid(
        run["id"] == int(run_id) and run["run_attempt"] == 1
        and run["repository"]["id"] == REPO_ID
        and run["event"] == "issue_comment" and run["actor"]["login"] == OWNER
        and run["head_sha"] == identity["commit"] and run["head_branch"] == "main"
        and run["path"] == ".github/workflows/apart-seo-research.yml"
        and run["status"] == "completed" and run["conclusion"] in ("failure", "cancelled", "timed_out"),
        "original run not failed",
    )
    # The attempt-specific endpoint proves attempt 1 even when a Job object
    # omits run_attempt (as in the documented GitHub REST example).
    mark("source-job")
    jobs = request(url + "/attempts/1/jobs?per_page=100", headers)
    valid(jobs["total_count"] == len(jobs["jobs"]) <= 100, "jobs incomplete")
    (job,) = [j for j in jobs["jobs"] if j["name"] == "private"]
    valid(
        job["run_id"] == int(run_id) and job.get("run_attempt", 1) == 1
        and job["head_sha"] == identity["commit"] and job["status"] == "completed"
        and job["conclusion"] in ("failure", "cancelled", "timed_out"), "original job",
    )
    mark("source-step")
    (step,) = [s for s in job["steps"] if s["name"] == "Run python3 -B _seo/run.py research"]
    valid(step["status"] == "completed" and step["conclusion"] in ("failure", "cancelled", "timed_out"),
          "original step")
    start, end = github_instant(step["started_at"]), github_instant(step["completed_at"])
    valid(
        github_instant(run["run_started_at"]) <= start <= end <= now - timedelta(minutes=5)
        and end - start <= timedelta(minutes=10)
        and start.astimezone(PARIS).date().isoformat() == identity["cycle"]
        and now - start <= timedelta(days=28), "unsafe provider-history window",
    )
    return start, end


def read_sealed(store, cmd):
    n = cmd["round"]
    root = f"paid-research/apart/{cmd['cycle']}/"
    path = root + f"r{n}-"
    raw = store.current(path + "receipt.json")
    valid(hashlib.sha256(raw).hexdigest() == cmd["source_receipt_sha256"], "receipt digest")
    rec = decode(raw)
    identity = rec["identity"]
    valid(rec["status"] == "UNCERTAIN" and identity["schema"] == "apart/1"
          and identity["round"] == n and identity["cycle"] == cmd["cycle"],
          "not an uncertain expanded round")
    result_raw = private_bytes(store, path + "result.json", rec["result"])
    valid(store.current(path + "result.json") == result_raw, "result changed")
    result = decode(result_raw)
    valid(result["identity"] == identity and result["status"] == "UNCERTAIN"
          and result["actual_micro_usd"] is None and result["cumulative_actual_micro_usd"] is None,
          "original result")
    claim_name = claim_path(root, n)
    claim_raw = private_bytes(store, claim_name, result["claim"])
    valid(store.current(claim_name) == claim_raw, "claim changed")
    claim = decode(claim_raw)
    valid(claim["identity"] == identity, "claim identity")
    tasks, parts = claim["tasks"], result["parts"]
    valid(1 <= len(tasks) <= 8 and 0 <= len(parts) < len(tasks)
          and len({task_key(t) for t in tasks}) == len(tasks)
          and claim["reserve_micro_usd"] == ROUND_QUOTE * len(tasks)
          and claim["reserve_micro_usd"] <= claim["cumulative_reserved_micro_usd"] <= 500000,
          "claim bounds")
    saved = []
    for index, pin in enumerate(parts, 1):
        name = path + f"task-{index}.json"
        part_raw = private_bytes(store, name, pin)
        valid(store.current(name) == part_raw, "part changed")
        part = decode(part_raw)
        data, t = part["data"], tasks[index - 1]
        cost = data["cost_micro_usd"]
        valid(part["claim"] == result["claim"] and part["index"] == index
              and data["seed"] == t["keywords"][0] and data["language"] == t["language_code"]
              and data["location"] == t["location_code"] and 0 <= len(data["rows"]) <= t["limit"]
              and type(cost) is int and 0 <= cost <= ROUND_QUOTE, "part identity")
        saved.append(cost)
    prior = 0
    if n > 1:
        name = root + f"r{n-1}-receipt.json"
        previous_raw = private_bytes(store, name, claim["previous"])
        valid(store.current(name) == previous_raw, "previous receipt changed")
        previous = decode(previous_raw)
        name = root + f"r{n-1}-result.json"
        prev_raw = private_bytes(store, name, previous["result"])
        valid(store.current(name) == prev_raw, "previous result changed")
        prev = decode(prev_raw)
        valid(previous["status"] == prev["status"] == "SETTLED"
              and previous["identity"] == prev["identity"]
              and previous["identity"]["cycle"] == cmd["cycle"]
              and previous["identity"]["round"] == n - 1
              and previous["identity"]["schema"] == "apart/1", "previous settlement")
        prior = prev["cumulative_actual_micro_usd"]
        valid(type(prior) is int
              and 0 <= prior <= claim["cumulative_reserved_micro_usd"] - claim["reserve_micro_usd"],
              "previous cost")
    else:
        valid(claim["previous"] is None
              and claim["cumulative_reserved_micro_usd"] == claim["reserve_micro_usd"], "first round")
    return root, identity, claim, result, saved, prior


def task_key(t):
    k = t["keywords"]
    valid(isinstance(k, list) and len(k) == 1 and isinstance(k[0], str) and 1 <= len(k[0]) <= 255
          and isinstance(t["language_code"], str) and re.fullmatch(r"[a-z]{2}", t["language_code"])
          and type(t["location_code"]) is int and t["location_code"] > 0
          and type(t["limit"]) is int and t["limit"] == 50, "task key")
    return k[0], t["language_code"], t["location_code"], t["limit"]


def free_list(env, start, end, mark=lambda *_: None):
    # Constant read-only ID-list path, no configurable URL and no paid execution.
    auth = base64.b64encode((env["DATAFORSEO_LOGIN"] + ":" + env["DATAFORSEO_PASSWORD"]).encode()).decode()
    headers = {"Authorization": "Basic " + auth, "Content-Type": "application/json"}
    fmt = "%Y-%m-%d %H:%M:%S +00:00"
    window = {"datetime_from": (start - timedelta(seconds=10)).strftime(fmt),
              "datetime_to": (end + timedelta(seconds=10)).strftime(fmt),
              "limit": 1000, "offset": 0, "sort": "asc", "include_metadata": True}
    mark("provider-request")
    raw = request(FREE, headers, json.dumps([window]).encode())
    mark("provider-envelope")
    (task,) = raw["tasks"]
    rows = task["result"]
    valid(raw["status_code"] == task["status_code"] == 20000
          and raw["tasks_count"] == 1 and raw["tasks_error"] == 0
          and cost_micro(raw["cost"]) == cost_micro(task["cost"]) == 0
          and task["path"] == ["v3", "dataforseo_labs", "id_list"]
          and isinstance(rows, list) and len(rows) == task["result_count"] < 1000,
          "incomplete or non-free provider list")
    return window, rows


# Shape-only inspection of provider records. No raw metadata, keywords, arbitrary
# strings, credentials or other account records are persisted.
def is_keyword_ideas(value):
    return isinstance(value, str) and value.removesuffix("/") in {
        PROVIDER_PATH, "/" + PROVIDER_PATH, ENDPOINT
    }


def utc_provider(value):
    # The documentation gives a hyphen-separated time format in the field
    # description and colon-separated times in examples. Both represent UTC.
    valid(isinstance(value, str), "provider timestamp")
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2} [0-9]{2})-([0-9]{2})-([0-9]{2})( \+00:00)", value)
    if m:
        value = f"{m[1]}:{m[2]}:{m[3]}{m[4]}"
    return instant(value)


def integer(value):
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,10}", value):
        return int(value)
    return None


def boolean(value):
    if type(value) is bool:
        return value
    if value in ("true", "false"):
        return value == "true"
    return None


def status_code(row):
    codes = []
    for key in ("status", "status_code"):
        n = integer(row.get(key))
        if n is not None and 10000 <= n <= 60000:
            codes.append(n)
    valid(codes and len(set(codes)) == 1, "provider status")
    return str(codes[0])


def normalized_keywords(value):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        return None
    return [unicodedata.normalize("NFC", v.lower()) for v in value]


FIELDS = ("keywords", "language_code", "location_code", "limit",
          "closely_variants", "include_clickstream_data", "include_serp_info",
          "ignore_synonyms", "offset", "filters", "order_by", "offset_token")
CORE = ("keywords", "language_code", "location_code", "limit")
FLAGS = ("closely_variants", "include_clickstream_data", "include_serp_info")


def shape(value):
    return ("null" if value is None else "boolean" if type(value) is bool
            else "integer" if type(value) is int else "string" if isinstance(value, str)
            else "list" if isinstance(value, list) else "object" if isinstance(value, dict)
            else "other")


def field_value(key, value):
    if key == "keywords":
        return normalized_keywords(value)
    if key in ("location_code", "limit", "offset"):
        return integer(value)
    if key in FLAGS + ("ignore_synonyms",):
        return boolean(value)
    if key == "language_code":
        return value.lower() if isinstance(value, str) else None
    return value


def compare_fields(meta, expected):
    return {
        k: ("missing" if k not in meta else
            "match" if field_value(k, meta[k]) == field_value(k, expected[k]) else "mismatch")
        for k in CORE + FLAGS
    }


def candidate_diagnostics(rows, tasks):
    out = []
    other_endpoint_count = 0
    truncated_count = 0
    for pos, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            if len(out) < 16:
                out.append({"row": pos, "record_shape": shape(row)})
            else:
                truncated_count += 1
            continue
        endpoint = is_keyword_ideas(row.get("url"))
        meta = row.get("metadata")
        fields = {k: shape(meta[k]) for k in FIELDS if isinstance(meta, dict) and k in meta}
        seed = normalized_keywords(meta.get("keywords")) if isinstance(meta, dict) else None
        candidates = [i for i, t in enumerate(tasks, 1)
                      if seed is not None and seed == normalized_keywords(t["keywords"])]
        if not endpoint and not candidates:
            other_endpoint_count += 1
            continue
        if len(out) >= 16:
            truncated_count += 1
            continue
        info = {"row": pos, "exact_endpoint": endpoint, "metadata_shape": shape(meta),
                "metadata_field_shapes": fields, "candidate_indices": candidates,
                "url_shape": shape(row.get("url")),
                "looks_like_keyword_ideas": isinstance(row.get("url"), str) and
                    row["url"].rstrip("/").endswith("/google/keyword_ideas/live"),
                "top_data_shape": shape(row.get("data")), "top_tag_shape": shape(row.get("tag")),
                "metadata_data_shape": shape(meta.get("data")) if isinstance(meta, dict) else "null",
                "metadata_tag_shape": shape(meta.get("tag")) if isinstance(meta, dict) else "null",
                "status_shape": shape(row.get("status")),
                "status_code_shape": shape(row.get("status_code")),
                "posted_shape": shape(row.get("datetime_posted")),
                "done_shape": shape(row.get("datetime_done")), "cost_shape": shape(row.get("cost")),
                "status_code": None, "posted_utc": None, "done_utc": None, "cost_micro_usd": None}
        # Only candidate seed records carry provider IDs, timestamps or charge values.
        if candidates:
            info["candidate_fields"] = [
                {"index": i, "fields": compare_fields(meta, tasks[i - 1])}
                for i in candidates
            ]
            if isinstance(row.get("id"), str) and UUID.fullmatch(row["id"]):
                info["id"] = row["id"]
            for field, converter in (
                ("status_code", lambda: status_code(row)),
                ("posted_utc", lambda: utc_provider(row["datetime_posted"]).isoformat()),
                ("done_utc", lambda: utc_provider(row["datetime_done"]).isoformat()),
                ("cost_micro_usd", lambda: cost_micro(row["cost"])),
            ):
                try:
                    info[field] = converter()
                except (KeyError, TypeError, ValueError):
                    pass
        out.append(info)
    return {"rows": out, "other_endpoint_count": other_endpoint_count,
            "truncated_count": truncated_count}


def reconcile_rows(rows, tasks, saved, start, end):
    matches, seen = {}, set()
    for row in rows:
        valid(isinstance(row, dict), "provider list record")
        if not is_keyword_ideas(row.get("url")):
            continue
        posted = utc_provider(row["datetime_posted"])
        valid(start - timedelta(seconds=10) <= posted <= end + timedelta(seconds=10), "provider time")
        metadata = row.get("metadata")
        valid(isinstance(metadata, dict) and normalized_keywords(metadata.get("keywords")) is not None,
              "missing provider metadata")
        seeded = [i for i, t in enumerate(tasks, 1)
                  if normalized_keywords(t["keywords"]) == normalized_keywords(metadata["keywords"])]
        if not seeded:
            continue
        # A matching seed with missing locale cannot be safely ruled unrelated.
        valid(field_value("language_code", metadata.get("language_code")) is not None
              and integer(metadata.get("location_code")) is not None, "missing provider locale")
        possible = [i for i in seeded
                    if field_value("language_code", metadata["language_code"]) == tasks[i - 1]["language_code"]
                    and integer(metadata["location_code"]) == tasks[i - 1]["location_code"]]
        if not possible:
            continue
        valid(len(possible) == 1, "ambiguous task key")
        index = possible[0]
        expected = tasks[index - 1]
        fields = compare_fields(metadata, expected)
        valid(all(fields[k] == "match" for k in CORE), "provider core mismatch")
        valid(not any(fields[k] == "mismatch" for k in FLAGS), "provider option mismatch")
        # Existing successful task parts independently prove completion and cost.
        # ID-list metadata can omit a submitted option; do not infer its value.
        # A new, unsaved task still needs every non-default flag reported.
        if index > len(saved):
            valid(fields["closely_variants"] == "match", "unsaved task option unavailable")
        valid((metadata.get("ignore_synonyms") is None or boolean(metadata["ignore_synonyms"]) is False)
              and (metadata.get("offset") is None or integer(metadata["offset"]) == 0)
              and all(not metadata.get(k) for k in ("filters", "order_by", "offset_token"))
              and start - timedelta(seconds=2) <= posted <= end + timedelta(seconds=2)
              and index not in matches and UUID.fullmatch(row["id"]) and row["id"] not in seen,
              "ambiguous provider match")
        status = status_code(row)
        completed = row.get("datetime_done")
        if completed:
            valid(utc_provider(completed) >= posted, "provider completion time")
        cost = cost_micro(row["cost"])
        matches[index] = {
            "index": index, "id": row["id"], "posted_utc": posted.isoformat(),
            "done_utc": utc_provider(completed).isoformat() if completed else None,
            "status": status, "cost_micro_usd": cost,
            "unreported_options": [k for k in FLAGS if fields[k] == "missing"],
        }
        seen.add(row["id"])
    for i, cost in enumerate(saved, 1):
        row = matches.get(i)
        valid(row and row["status"] == "20000" and row["cost_micro_usd"] == cost,
              "saved cost not corroborated")
    next_index = len(saved) + 1
    # The paid loop exited on the first failure; no later task could start.
    valid(all(i <= next_index for i in matches), "unexpected later provider task")
    extra = matches.get(next_index)
    if extra and extra["done_utc"] and (extra["status"] == "20000" or int(extra["status"]) >= 40000):
        exact = sum(saved) + extra["cost_micro_usd"]
        state = "PROVIDER_HISTORY_COMPLETED"
    else:
        exact = None
        state = "PROVIDER_HISTORY_PENDING" if extra else "NO_PROVIDER_RECORD"
    return state, exact, [matches[i] for i in sorted(matches)]


def run(env, now, mark=lambda *_: None):
    mark("command")
    cmd = command(env, "reconcile", now=now)
    mark("private-storage")
    store = Storage(env["SEO_OPS_STORAGE_TOKEN"])
    mark("original-seals")
    root, identity, claim, original, saved, prior = read_sealed(store, cmd)
    start, end = source_window(env, identity, now, mark)
    window, rows = free_list(env, start, end, mark)
    # A separate, minimal immutable acknowledgment proves a zero-cost provider
    # response was received even if the subsequent exact-match gate rejects it.
    name = f"r{cmd['round']}-reconciliation-{env['GITHUB_RUN_ID']}"
    mark("provider-readback")
    provider = store.put(root + name + "-provider.json", {
        "schema": "apart-cost-provider-receipt/1",
        "original_run": identity["run"], "round": cmd["round"],
        "original_receipt_sha256": cmd["source_receipt_sha256"],
        "reconciliation_run": env["GITHUB_RUN_ID"], "checked_utc": now.isoformat(),
        "endpoint": FREE, "request_cost_micro_usd": 0, "window": window,
        "provider_row_count": len(rows),
        "candidate_diagnostics": candidate_diagnostics(rows, claim["tasks"]),
    })
    mark("provider-match")
    try:
        state, exact, matched = reconcile_rows(rows, claim["tasks"], saved, start, end)
    except Exception as error:
        # Failure diagnostics are private and use fixed local reason codes only.
        reasons = frozenset({"provider list record", "provider timestamp", "unexpected time zone",
                             "provider time", "missing provider metadata", "missing provider locale",
                             "ambiguous task key", "provider core mismatch", "provider option mismatch",
                             "unsaved task option unavailable", "ambiguous provider match",
                             "provider status", "provider completion time",
                             "invalid or inexact provider cost", "invalid numeric cost",
                             "unreconcilable provider cost", "saved cost not corroborated",
                             "unexpected later provider task"})
        reason = error.args[0] if type(error) is ValueError and error.args and isinstance(error.args[0], str) else None
        store.put(root + name + "-diagnostic.json", {
            "schema": "apart-cost-match-diagnostic/1",
            "provider_receipt": provider,
            "reason": reason if reason in reasons else "provider-shape-invalid",
            "original_status": "UNCERTAIN",
            "known_cycle_actual_micro_usd": prior + sum(saved),
        })
        raise
    report = {
        "schema": "apart-cost-reconciliation/1", "status": state,
        "original_status": "UNCERTAIN", "original_run": identity["run"], "round": cmd["round"],
        "original_receipt_sha256": cmd["source_receipt_sha256"], "claim": original["claim"],
        "checked_utc": now.isoformat(), "reconciliation_run": env["GITHUB_RUN_ID"],
        "endpoint": FREE, "request_cost_micro_usd": 0, "window": window, "matched": matched,
        "provider_receipt": provider,
        "known_round_actual_micro_usd": sum(saved), "provider_round_actual_micro_usd": exact,
        "known_cycle_actual_micro_usd": prior + sum(saved),
        "provider_cycle_actual_micro_usd": None if exact is None else prior + exact,
        "cycle_reserved_micro_usd": claim["cumulative_reserved_micro_usd"],
        "over_quote": None if exact is None else (
            exact > claim["reserve_micro_usd"] or any(row["cost_micro_usd"] > ROUND_QUOTE for row in matched)
        ),
    }
    # New immutable report; do not rewrite original claims/results/receipts.
    mark("private-result")
    store.put(root + name + ".json", report)


# Only these locally defined labels and an allowlisted HTTP code cross the
# process boundary. Never echo exception text, URLs, credentials or metadata.
PHASES = frozenset({"command", "private-storage", "original-seals", "source-run",
                    "source-job", "source-step", "provider-request", "provider-envelope",
                    "provider-readback", "provider-match", "private-result"})


def main(env=None, now=None):
    phase = None

    def mark(label):
        nonlocal phase
        valid(label in PHASES, "diagnosis label")
        phase = label

    try:
        run(env if env is not None else os.environ, now or datetime.now(timezone.utc), mark)
    except Exception as error:
        status = ""
        if isinstance(error, HTTPError) and type(error.code) is int and 300 <= error.code < 600:
            status = f" HTTP {error.code}"
        diagnostic = phase if phase in PHASES else "unknown"
        return f"Apart cost reconciliation halted [{diagnostic}]{status}. Check private report before further action."
    return None


if __name__ == "__main__":
    sys.exit(main())
