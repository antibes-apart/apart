"""One reviewed, bounded batch. No retries or redirects."""

import base64
import json
import re
import unicodedata
from datetime import datetime
from decimal import Decimal

from evidence import LEGACY_MARKETS, MARKETS
from private import request, valid

ENDPOINT = "https://api.dataforseo.com/v3/dataforseo_labs/google/keyword_ideas/live"
RESULT_LIMIT = 20
QUOTE = 12000 + RESULT_LIMIT * 120


def key(text):
    return " ".join(
        re.findall(
            r"[^\W_]+",
            "".join(
                c
                for c in unicodedata.normalize("NFKD", text.casefold())
                if not unicodedata.combining(c)
            ),
        )
    )


ROUND_LIMIT = 50
ROUND_QUOTE = 12000 + ROUND_LIMIT * 120


def compile_batch(plan, evidence, now, *, expanded=False):
    limit = ROUND_LIMIT if expanded else RESULT_LIMIT
    reserve = ROUND_QUOTE if expanded else QUOTE
    valid(
        plan["quote"]
        == dict(
            endpoint=ENDPOINT,
            base_micro_usd=12000,
            per_result_micro_usd=120,
            limit=limit,
        ),
        "price",
    )
    valid(
        0
        <= now.timestamp() - datetime.fromisoformat(plan["reviewed_utc"]).timestamp()
        <= 3600
        and plan["reviewed_utc"].endswith(("+00:00", "Z")),
        "expired review",
    )
    rows = plan["selections"]
    valid(
        type(rows) is list
        and 1 <= len(rows) <= (8 if expanded else 4)
        and type(plan["cap_micro_usd"]) is int
        and len(rows) * reserve <= plan["cap_micro_usd"] <= 500000,
        "budget",
    )
    seen, tasks = set(), []
    for row in rows:
        seed, market, lang = row["seed"], row["market"], row["language"]
        valid(isinstance(market, str) and market in MARKETS, "market")
        spec = MARKETS[market]
        country, code = spec["gsc_country"], spec["location_code"]
        valid(
            isinstance(lang, str) and lang in spec["languages"]
            and (expanded or LEGACY_MARKETS.get(market) == lang),
            "query locale",
        )
        url = row["url"]
        valid(url in evidence["pages"], "canonical evidence owner")
        page = evidence["pages"][url]
        valid(
            page["language"] in {"en", "fr"}
            and page["current"]
            and (expanded or (page["language"] == lang and
                             any(p["url"] == url for p in evidence["proposals"]))),
            "intent",
        )
        # Query locale is not inferred from the language of the current
        # published evidence page, nor from a country-only GSC row.
        # Cross-locale exploration must pin its actual source page language,
        # record a deliberate locale rationale, and cite a current linked source.
        cross = page["language"] != lang
        linked = page["sources"].get(row.get("context_source"), [])
        source_current = any(s.get("current") is True for s in linked)
        if cross:
            rationale = row.get("locale_reason")
            valid(
                expanded and row.get("evidence_language") == page["language"]
                and isinstance(rationale, str)
                and 20 <= len(rationale.strip()) <= 500
                and bool(key(rationale))
                and source_current,
                "cross-locale evidence",
            )
        elif "evidence_language" in row:
            valid(row["evidence_language"] == page["language"], "evidence language")
        observed = any(
            r["keys"] == [url, country] and r["impressions"] > 0
            for r in evidence["tables"]["page,country"]
        )
        valid(
            isinstance(row["reason"], str)
            and 15 <= len(row["reason"].strip()) <= 500
            and (
                (observed and not cross and (not expanded or row.get("anchor") != "gap"))
                or source_current
            ),
            "market rationale",
        )
        valid(
            3 <= len(seed) <= 80
            and seed == " ".join(seed.split())
            and all(c.isalnum() or c in " '-’" for c in seed)
            and 2 <= len(key(seed).split()) <= 10
            and (market, lang, key(seed)) not in seen,
            "seed",
        )
        seen.add((market, lang, key(seed)))
        tasks.append(
            dict(
                keywords=[seed],
                language_code=lang,
                location_code=code,
                limit=limit,
                closely_variants=True,
                include_serp_info=False,
                include_clickstream_data=False,
            )
        )
    return tasks


def balance(env):
    auth = base64.b64encode(
        (env["DATAFORSEO_LOGIN"] + ":" + env["DATAFORSEO_PASSWORD"]).encode()
    ).decode()
    headers = {"Authorization": "Basic " + auth, "Content-Type": "application/json"}
    raw = request("https://api.dataforseo.com/v3/appendix/user_data", headers)
    (task,) = raw["tasks"]
    (account,) = task["result"]
    valid(
        raw["status_code"] == task["status_code"] == 20000
        and raw["cost"] == task["cost"] == 0,
        "account",
    )
    amount = account["money"]["balance"]
    valid(type(amount) in (int, Decimal) and amount >= 0, "balance")
    return headers, int(amount * 1000000)


def volume(value):
    valid(value is None or type(value) is int and value >= 0, "volume")
    return value


def cost_micro(value):
    valid(type(value) in (int, Decimal), "invalid or inexact provider cost")
    d = Decimal(str(value))
    valid(
        d.is_finite() and 0 <= d <= 100_000 and len(d.as_tuple().digits) <= 32,
        "invalid numeric cost",
    )
    if d == 0:
        return 0
    if d < Decimal("0.000001"):
        raise ValueError("unreconcilable provider cost")
    n, q = d.as_integer_ratio()
    cost, rem = divmod(n * 1_000_000, q)
    valid(rem == 0, "unreconcilable provider cost")
    return cost


def parse_result(raw, expected):
    target = json.loads(expected)[0]
    valid(
        isinstance(raw, dict)
        and raw.get("status_code") == 20000
        and raw.get("tasks_count") == 1
        and raw.get("tasks_error") == 0
        and isinstance(raw.get("tasks"), list)
        and len(raw["tasks"]) == 1,
        "provider envelope",
    )
    task = raw["tasks"][0]
    actual = cost_micro(raw["cost"])
    valid(
        task["status_code"] == 20000
        and cost_micro(task["cost"]) == actual
        and task.get("result_count") == 1,
        "provider task/charge",
    )
    (result,) = task["result"]
    valid(
        result["se_type"] == "google"
        and result["seed_keywords"] == [x.lower() for x in target["keywords"]]
        and result["location_code"] == target["location_code"]
        and result["language_code"] == target["language_code"]
        and result["offset"] == 0,
        "wrong provider seed/mode binding",
    )
    items = result.get("items")
    if items is None and result.get("items_count") == 0:
        items = []
    valid(
        isinstance(items, list)
        and type(result["items_count"]) is int
        and len(items) == result["items_count"] <= target["limit"],
        "invalid number of provider rows",
    )
    observed = []
    for row in items:
        keyword = row["keyword"]
        valid(
            isinstance(keyword, str) and 0 < len(keyword) <= 255, "invalid keyword row"
        )
        info = row.get("keyword_info") or {}
        points = info.get("monthly_searches") or []
        valid(isinstance(points, list) and len(points) <= 24, "invalid provider trends")
        by_month = []
        for point in points:
            y, m = point["year"], point["month"]
            valid(
                type(y) is int
                and 2000 <= y <= datetime.now().year
                and type(m) is int
                and 1 <= m <= 12,
                "invalid provider month",
            )
            by_month.append(
                {
                    "month": f"{y:04d}-{m:02d}",
                    "search_volume": volume(point["search_volume"]),
                }
            )
        observed.append(
            {
                "keyword": keyword,
                "estimated_monthly_search_volume": volume(info.get("search_volume")),
                "monthly_searches": by_month,
            }
        )
    return {"seed": target["keywords"][0], "cost_micro_usd": actual, "rows": observed}


def execute(store, path, identity, tasks, evidence, env):
    headers, available = balance(env)
    valid(available >= len(tasks) * QUOTE, "insufficient credit")
    known = {key(r["keys"][0]) for r in evidence["tables"]["query,page,country"]}
    known.update(key(t["keywords"][0]) for t in tasks)
    claim = store.put(
        path + "claim.json",
        dict(identity=identity, tasks=tasks, reserve_micro_usd=len(tasks) * QUOTE),
    )
    outcome = dict(
        identity=identity,
        claim=claim,
        status="UNCERTAIN",
        results=[],
        actual_micro_usd=None,
    )
    total = 0
    try:
        for t in tasks:
            body = json.dumps([t]).encode()
            result = parse_result(request(ENDPOINT, headers, body), body)
            result.update(language=t["language_code"], location=t["location_code"])
            for row in result["rows"]:
                row["new_to_sample"] = key(row["keyword"]) not in known
            outcome["results"].append(result)
            total += result["cost_micro_usd"]
            if result["cost_micro_usd"] > QUOTE:
                outcome.update(status="OVER_QUOTE", actual_micro_usd=total)
                break
        else:
            outcome.update(status="SETTLED", actual_micro_usd=total)
    finally:
        pin = store.put(path + "result.json", outcome)
        store.put(
            path + "receipt.json",
            dict(identity=identity, result=pin, status=outcome["status"]),
        )
    valid(outcome["status"] == "SETTLED", "hold")
