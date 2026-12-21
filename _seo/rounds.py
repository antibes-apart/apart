"""Optional, owner-reviewed rounds. Only fixed slots can reserve a charge."""

import json
from datetime import datetime

import paid
from private import decode, receipt, valid

CEILING = 500_000


def private_bytes(store, path, pin):
    raw = store.read(path, pin["storage_commit"])
    valid(receipt(path.split("/")[-1], pin["storage_commit"], raw) == pin, "receipt")
    return raw


def pinned(store, path, pin):
    return decode(private_bytes(store, path, pin))


def prefix(identity):
    return f"r{identity['round']}-" if "round" in identity else ""


def read_plan(store, root, identity):
    name = prefix(identity) + "plan.json"
    commit = identity["plan_commit"]
    raw = store.read(root + name, commit)
    valid(receipt(name, commit, raw)["sha256"] == identity["plan_sha256"], "plan")
    plan = decode(raw)
    valid(plan["cycle"] == identity["cycle"], "cycle")
    if "round" in identity:
        valid(
            plan["schema"] == "apart-plan/2"
            and type(plan["round"]) is int
            and 1 <= plan["round"] <= 3
            and plan["round"] == identity["round"],
            "round",
        )
    else:
        valid(plan["schema"] == "apart-plan/1" and "round" not in plan, "legacy")
    return plan


def check_price(store, identity, plan, now):
    pin = plan["price_pin"]
    valid(pin["storage_commit"] != identity["plan_commit"], "separate price commit")
    price = pinned(
        store, f"budget/apart/{identity['cycle']}/{prefix(identity)}price.json", pin
    )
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


def text_field(value, minimum=20):
    return (
        isinstance(value, str)
        and minimum <= len(value.strip()) <= 500
        and bool(paid.key(value))
    )


def review(plan, seen):
    # Dot assigns a stable, language-independent decision and focus across markets.
    # Same-round market comparisons are allowed. Later rounds must change the intent.
    n = plan["round"]
    if n == 1:
        valid(plan["previous"] is None, "initial round")
    else:
        valid(
            text_field(plan["unanswered"])
            and text_field(plan["finding"])
            and plan["unanswered"].strip().endswith("?"),
            "follow-up",
        )
        question = ("question", paid.key(plan["unanswered"]))
        valid(question not in seen, "repeated follow-up")
        seen[question] = n
    for row in plan["selections"]:
        valid(
            row["decision"]
            in {
                "lodging",
                "transport",
                "itinerary",
                "season",
                "access",
                "comparison",
                "events",
                "budget",
            }
            and text_field(row["focus"], 3)
            and text_field(row["stay_link"]),
            "decision",
        )
        valid(row["anchor"] in {"existing", "gap"}, "anchor")
        if row["anchor"] == "gap":
            valid(
                text_field(row["gap"])
                and text_field(row["ownership_check"])
                and row.get("context_source"),
                "documented gap",
            )
        seed = (row["market"], row["language"], paid.key(row["seed"]))
        intent = (row["decision"], tuple(sorted(set(paid.key(row["focus"]).split()))))
        valid(
            seed not in seen and seen.get(intent, n) == n,
            "duplicate or repeated intent",
        )
        seen[seed] = seen[intent] = n


def reservation(identity, plan, tasks, prior):
    reserve = len(tasks) * paid.ROUND_QUOTE
    cumulative = prior + reserve
    valid(0 < cumulative <= plan["cap_micro_usd"] <= CEILING, "combined budget")
    return dict(
        identity=identity,
        previous=plan["previous"],
        tasks=tasks,
        reserve_micro_usd=reserve,
        cumulative_reserved_micro_usd=cumulative,
    )


def claim_path(root, n):
    # The first create-only PUT contends on the same key as legacy mode.
    return root + ("claim.json" if n == 1 else f"r{n}-claim.json")


def history(store, root, current, plan, evidence, env, verify_run):
    """Walk the exact chain backwards, then recompute reservations forwards."""
    chain = []
    child = plan
    runs = {current["run"]}
    for n in range(current["round"] - 1, 0, -1):
        path = root + f"r{n}-"
        sealed = private_bytes(store, path + "receipt.json", child["previous"])
        rec = decode(sealed)
        # A pin on another branch or a deleted receipt cannot reopen a slot.
        valid(
            store.current(path + "receipt.json") == sealed, "receipt no longer current"
        )
        identity = rec["identity"]
        valid(
            rec["status"] == "SETTLED"
            and identity["cycle"] == current["cycle"]
            and identity["schema"] == "apart/1"
            and identity["round"] == n
            and identity["run"] not in runs,
            "prior identity",
        )
        runs.add(identity["run"])
        info = verify_run(env, identity, "research", "completed")
        valid(
            datetime.fromisoformat(info["updated_at"])
            <= datetime.fromisoformat(child["reviewed_utc"]),
            "review before settlement",
        )
        old = read_plan(store, root, identity)
        valid(
            old["gsc_receipt"] == plan["gsc_receipt"]
            and old["deployment"] == plan["deployment"]
            and old["price_pin"] == identity["price_pin"]
            and old["cap_micro_usd"] == plan["cap_micro_usd"]
            and all(
                identity["deployment"][k] == v for k, v in old["deployment"].items()
            ),
            "changed cycle",
        )
        started = datetime.fromisoformat(info["run_started_at"])
        reviewed = datetime.fromisoformat(old["reviewed_utc"])
        valid(reviewed <= started, "late review")
        check_price(store, identity, old, started)
        tasks = paid.compile_batch(old, evidence, started, expanded=True)
        result = pinned(store, path + "result.json", rec["result"])
        valid(
            result["status"] == "SETTLED"
            and result["identity"] == identity
            and len(result["parts"]) == len(tasks),
            "incomplete manifest",
        )
        slot = claim_path(root, n)
        sealed_claim = private_bytes(store, slot, result["claim"])
        valid(store.current(slot) == sealed_claim, "claim no longer current")
        claim = decode(sealed_claim)
        costs = 0
        ideas = set()
        for index, (task, pin) in enumerate(zip(tasks, result["parts"]), 1):
            part = pinned(store, path + f"task-{index}.json", pin)
            data = part["data"]
            cost = data["cost_micro_usd"]
            valid(
                part["claim"] == result["claim"]
                and part["index"] == index
                and data["seed"] == task["keywords"][0]
                and data["language"] == task["language_code"]
                and data["location"] == task["location_code"]
                and len(data["rows"]) <= task["limit"]
                and type(cost) is int
                and 0 <= cost <= paid.ROUND_QUOTE,
                "part",
            )
            costs += cost
            ideas.update(paid.key(row["keyword"]) for row in data["rows"])
        valid(costs == result["actual_micro_usd"], "settlement")
        chain.append((identity, old, tasks, claim, costs, result, ideas))
        child = old

    reserved = spent = 0
    seen = {}
    known = {
        paid.key(row["keys"][0]) for row in evidence["tables"]["query,page,country"]
    }
    for identity, old, tasks, claim, costs, result, ideas in reversed(chain):
        review(old, seen)
        valid(claim == reservation(identity, old, tasks, reserved), "prior reservation")
        reserved = claim["cumulative_reserved_micro_usd"]
        spent += costs
        valid(result["cumulative_actual_micro_usd"] == spent, "cumulative settlement")
        known.update(ideas)
        known.update(paid.key(t["keywords"][0]) for t in tasks)
    review(plan, seen)
    return reserved, spent, known


def execute_round(store, root, identity, plan, tasks, evidence, env, verify_run):
    reserved, spent, known = history(
        store, root, identity, plan, evidence, env, verify_run
    )
    claim = reservation(identity, plan, tasks, reserved)
    headers, available = paid.balance(env)
    valid(available >= claim["reserve_micro_usd"], "insufficient credit")
    path = root + prefix(identity)
    known.update(paid.key(t["keywords"][0]) for t in tasks)
    claim_pin = store.put(claim_path(root, identity["round"]), claim)
    result = dict(
        identity=identity,
        claim=claim_pin,
        status="UNCERTAIN",
        parts=[],
        actual_micro_usd=None,
        cumulative_actual_micro_usd=None,
    )
    total = 0
    try:
        for index, task in enumerate(tasks, 1):
            body = json.dumps([task]).encode()
            data = paid.parse_result(paid.request(paid.ENDPOINT, headers, body), body)
            data.update(language=task["language_code"], location=task["location_code"])
            for row in data["rows"]:
                term = paid.key(row["keyword"])
                row["new_to_sample"] = term not in known
                known.add(term)
            part = store.put(
                path + f"task-{index}.json",
                dict(claim=claim_pin, index=index, data=data),
            )
            result["parts"].append(part)
            total += data["cost_micro_usd"]
            if data["cost_micro_usd"] > paid.ROUND_QUOTE:
                result.update(
                    status="OVER_QUOTE",
                    actual_micro_usd=total,
                    cumulative_actual_micro_usd=spent + total,
                )
                break
        else:
            result.update(
                status="SETTLED",
                actual_micro_usd=total,
                cumulative_actual_micro_usd=spent + total,
            )
    finally:
        pin = store.put(path + "result.json", result)
        store.put(
            path + "receipt.json",
            dict(identity=identity, result=pin, status=result["status"]),
        )
    valid(result["status"] == "SETTLED", "hold")
