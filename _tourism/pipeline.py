"""Build a deterministic tourism reference from reviewed snapshots."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

from acquire import insee_records, refresh_insee

ROOT = Path(__file__).resolve().parent
VERSION = 1
OPEN_LICENCE = "Etalab-2.0"
TTL = {
    "timetable_url": 2,
    "fare": 7,
    "hours_url": 14,
    "access_url": 90,
    "address": 365,
}
REQUIRED = {
    "area": {"name.fr"},
    "place": {"name.fr", "area", "category"},
    "stop": {"name.fr", "area", "mode"},
    "walk": {"origin", "destination", "access_url"},
    "amenity": {"name.fr", "area", "category"},
    "cost": {"subject", "fare"},
    "component": {"name.fr", "stops"},
}
OPTIONAL = {
    "area": {"name.en", "coordinates", "department_code", "region_code"},
    "place": {"name.en", "coordinates", "address", "hours_url", "sector", "toilet_type", "shower_count", "access_listed", "access_label"},
    "stop": {"name.en", "coordinates", "address", "timetable_url", "hours_url", "access_url"},
    "walk": {"access_feature"},
    "amenity": {"name.en", "coordinates", "address", "hours_url"},
    "cost": set(),
    "component": {"name.en"},
}
REFERENCES = {
    "area": {"area"},
    "origin": {"stop", "place", "amenity"},
    "destination": {"stop", "place", "amenity"},
    "subject": {"stop", "place", "amenity"},
    "stops": {"area", "stop", "place", "amenity", "walk", "cost"},
}
ID = re.compile(r"[a-z]+:[a-z][a-z0-9-]*:[a-z0-9][a-z0-9-]*")
SOURCE_ID = re.compile(r"[a-z][a-z0-9-]*")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def parse_date(value):
    check(isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value),
          f"Expected ISO date, got {value!r}")
    return date.fromisoformat(value)


def dump(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"Repeated JSON key {key!r}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def digest(value):
    return hashlib.sha256(dump(value).encode("utf-8")).hexdigest()


def https(value):
    if not isinstance(value, str) or any(c.isspace() or ord(c) < 32 for c in value):
        return False
    url = urlsplit(value)
    return bool(url.scheme == "https" and url.hostname and not url.username and not url.password)


def entity_id(value):
    check(isinstance(value, str) and ID.fullmatch(value), f"Invalid entity ID {value!r}")
    return value


def text_value(value):
    check(isinstance(value, str) and not any(unicodedata.category(c).startswith("C")
                                            for c in value), f"Invalid text {value!r}")
    value = unicodedata.normalize("NFC", " ".join(value.split()))
    check(0 < len(value) <= 160 and not any(c in value for c in "<>@"),
          f"Invalid public text {value!r}")
    return value


def normalize(field, value):
    if field in REFERENCES:
        if field == "stops":
            check(isinstance(value, list) and value, "Expected ordered component stops")
            return [entity_id(item) for item in value]
        return entity_id(value)
    if field == "coordinates":
        check(isinstance(value, list) and len(value) == 2, "Expected [longitude, latitude]")
        point = []
        for number, bound in zip(value, (180, 90)):
            check(type(number) in (int, float) and math.isfinite(number) and abs(number) <= bound,
                  f"Coordinate outside WGS84 range {value!r}")
            point.append(round(float(number), 6) or 0.0)
        return point
    if field in {"timetable_url", "hours_url", "access_url"}:
        check(https(value), f"Expected HTTPS information URL for {field}")
        return value
    if field == "fare":
        check(isinstance(value, dict) and set(value) == {"minor_units", "currency", "basis"}
              and type(value["minor_units"]) is int and value["minor_units"] >= 0
              and value["currency"] == "EUR", "Expected a nonnegative EUR fare in minor units")
        check(value["basis"] in ("per_person", "per_trip", "per_group"), "Unknown fare basis")
        return value
    if field in {"region_code", "department_code"}:
        check(isinstance(value, str) and re.fullmatch(r"[0-9A-Z]{2,3}", value),
              f"Invalid geographic code {value!r}")
        return value
    if field == "mode":
        check(value in ("rail", "bus", "tram", "ferry"), f"Unknown transport mode {value!r}")
        return value
    if field == "access_feature":
        check(value in ("footbridge",), f"Unknown path infrastructure {value!r}")
        return value
    if field == "toilet_type":
        check(value in ("listed", "chemical", "absent"), "Unknown documented toilet type")
        return value
    if field == "shower_count":
        check(type(value) is int and 0 <= value <= 100, "Invalid documented shower count")
        return value
    if field in {"access_listed", "access_label"}:
        check(type(value) is bool, f"Expected a documented yes/no for {field}")
        return value
    if field == "category":
        check(value in ("museum", "library", "park", "playground", "visitor-service", "beach"),
              f"Unknown place or amenity category {value!r}")
        return value
    return text_value(value)


def load_sources(path):
    sources = read_json(path)
    for key, source in sources.items():
        check(SOURCE_ID.fullmatch(key), f"Invalid source ID {key!r}")
        for field in ("publisher", "attribution", "cadence", "method"):
            check(isinstance(source[field], str) and source[field].strip(),
                  f"{key}: missing {field}")
        check(all(https(source[field]) for field in ("url", "terms_url")), f"{key}: invalid URL")
        policy = source["policy"]
        check(policy in {"licensed", "reference-only", "editorial", "synthetic", "pending"},
              f"{key}: unknown policy")
        if policy == "licensed":
            check(source["licence"] == OPEN_LICENCE, f"{key}: licence needs review")
        for kind, fields in source["fields"].items():
            check(kind in REQUIRED and set(fields) <= REQUIRED[kind] | OPTIONAL[kind],
                  f"{key}: invalid field allowlist for {kind}")
    return sources


def import_records(rows, sources, as_of, include_synthetic=False):
    candidates = defaultdict(lambda: defaultdict(dict))
    known_fields = defaultdict(set)
    seen = {}
    duplicates = 0
    for row in rows:
        check(set(row) <= {"id", "source", "observed_on", "valid_until", "updated_on",
                           "url", "fields", "confidence"}, "Unexpected snapshot fields")
        key = entity_id(row["id"])
        kind = key.split(":")[0]
        source_id = row["source"]
        source = sources[source_id]
        check(source["policy"] != "pending", f"{source_id}: source awaits rights review")
        check(source["policy"] != "synthetic" or include_synthetic, "Synthetic input in pilot")
        check(kind in source["fields"], f"{key}: unsupported entity kind for {source_id}")
        observed = parse_date(row["observed_on"])
        updated = parse_date(row["updated_on"]) if "updated_on" in row else None
        end = parse_date(row["valid_until"]) if "valid_until" in row else None
        check(updated is None or updated <= observed, f"{key}: update after observation")
        check(end is None or end > observed, f"{key}: expiry must follow observation")
        url = row.get("url", source["url"])
        check(https(url) and urlsplit(url).netloc in source["evidence_hosts"],
              f"{key}: evidence URL outside the registered source")
        check(row["confidence"] in ("high", "medium", "low"), f"{key}: invalid confidence")
        check(isinstance(row["fields"], dict) and row["fields"], f"{key}: missing fields")
        for field, raw in row["fields"].items():
            check(field in source["fields"][kind], f"{key}: unapproved field {field}")
            known_fields[key].add(field)
            value = normalize(field, raw)
            expiry = end
            if field in TTL:
                expiry = min(end, observed + timedelta(days=TTL[field])) if end else (
                    observed + timedelta(days=TTL[field]))
            evidence = {
                "source": source_id, "url": url, "observed_on": observed.isoformat(),
                "updated_on": updated.isoformat() if updated else None,
                "expires_on": expiry.isoformat() if expiry else None,
                "confidence": row["confidence"], "policy": source["policy"],
                "licence": source["licence"], "attribution": source["attribution"],
            }
            owner = (key, field, source_id, observed)
            fact = {"value": value, "provenance": evidence}
            if owner in seen:
                check(seen[owner] == fact, f"{key}: conflicting {field} on {observed} ({source_id})")
                duplicates += 1
                continue
            seen[owner] = fact
            if observed <= as_of:
                previous = candidates[key][field].get(source_id)
                if previous is None or previous["provenance"]["observed_on"] < observed.isoformat():
                    candidates[key][field][source_id] = fact

    entities = {}
    expired = []
    for key, fields in sorted(candidates.items()):
        kind = key.split(":")[0]
        normalized = {}
        for field, by_source in sorted(fields.items()):
            active = []
            for source_id, fact in sorted(by_source.items()):
                expiry = fact["provenance"]["expires_on"]
                if expiry and as_of >= parse_date(expiry):
                    expired.append({"id": key, "field": field, "source": source_id})
                else:
                    active.append(fact)
            if active:
                check(all(fact["value"] == active[0]["value"] for fact in active),
                      f"{key}: sources disagree on {field}; review before import")
                normalized[field] = {"value": active[0]["value"],
                                     "provenance": [fact["provenance"] for fact in active]}
        missing = REQUIRED[kind] - normalized.keys()
        if missing:
            unknown = missing - known_fields[key]
            check(not unknown, f"{key}: missing {sorted(unknown)}")
            continue
        if kind == "walk":
            check(normalized["origin"]["value"] != normalized["destination"]["value"],
                  f"{key}: walk requires distinct endpoints")
        entities[key] = {"id": key, "kind": kind, "fields": normalized}

    for entity in entities.values():
        entity["dependencies"] = dependencies(entity)
        for target in entity["dependencies"]:
            check(target in known_fields, f"{entity['id']}: unknown reference {target}")
    return resolve_dependencies(entities), {"duplicate_facts": duplicates, "expired": expired}


def dependencies(entity):
    refs = set()
    fields = entity["fields"]
    for field, kinds in REFERENCES.items():
        if field not in fields:
            continue
        value = fields[field]["value"]
        for ref in value if field == "stops" else [value]:
            check(ref.split(":")[0] in kinds, f"{entity['id']}: invalid {field} target {ref}")
            refs.add(ref)
    return sorted(refs)


def resolve_dependencies(entities):
    pending = dict(entities)
    resolved = {}
    while pending:
        ready = [key for key, entity in pending.items()
                 if all(target not in pending for target in entity["dependencies"])]
        check(ready, f"Cyclic entity references: {', '.join(sorted(pending))}")
        for key in ready:
            entity = pending.pop(key)
            if all(target in resolved for target in entity["dependencies"]):
                resolved[key] = {**entity, "dependency_hashes": {
                    target: digest(resolved[target]) for target in entity["dependencies"]}}
    return resolved


def eligible(entities):
    """Filter individual facts by licence, then remove incomplete dependent entities."""
    result = {}
    for key, entity in entities.items():
        fields = {}
        for field, fact in entity["fields"].items():
            evidence = [item for item in fact["provenance"] if item["policy"] == "licensed"
                        and item["licence"] == OPEN_LICENCE and item["confidence"] == "high"]
            if evidence:
                fields[field] = {**fact, "provenance": evidence}
        if REQUIRED[entity["kind"]] <= fields.keys():
            filtered = {**entity, "fields": fields}
            filtered["dependencies"] = dependencies(filtered)
            result[key] = filtered
    return resolve_dependencies(result)


def snapshot(as_of, rows, sources, view="reference", include_synthetic=False):
    entities, diagnostics = import_records(rows, sources, as_of, include_synthetic)
    if view == "eligible":
        entities = eligible(entities)
        diagnostics = {}
    return {"version": VERSION, "as_of": as_of.isoformat(), "view": view,
            "entities": entities, "diagnostics": diagnostics}


def diff(old, new):
    check(old["version"] == new["version"] == VERSION and old["view"] == new["view"],
          "Compare the same views and schema versions")
    before, after = old["entities"], new["entities"]
    shared = before.keys() & after.keys()
    return {
        "added": sorted(after.keys() - before.keys()),
        "removed": sorted(before.keys() - after.keys()),
        "changed": sorted(key for key in shared if before[key] != after[key]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--as-of", required=True, type=parse_date)
    build.add_argument("--view", choices=("reference", "eligible"), default="reference")
    build.add_argument("--fixture", choices=("before", "after"))
    build.add_argument("--insee-csv", type=Path)
    build.add_argument("--insee-observed-on", type=parse_date)
    compare = commands.add_parser("diff")
    compare.add_argument("before", type=Path)
    compare.add_argument("after", type=Path)
    refresh = commands.add_parser("refresh-insee")
    refresh.add_argument("--cache", required=True, type=Path)
    args = parser.parse_args()

    try:
        if args.command == "diff":
            print(dump(diff(read_json(args.before), read_json(args.after))), end="")
            return
        if args.command == "refresh-insee":
            print(dump(refresh_insee(args.cache)), end="")
            return
        check(bool(args.insee_csv) == bool(args.insee_observed_on),
              "Provide both --insee-csv and --insee-observed-on")
        rows = []
        for path in sorted((ROOT / "snapshots").glob("*.json")):
            if not (args.insee_csv and path.stem == "insee"):
                rows.extend(read_json(path))
        if args.insee_csv:
            rows.extend(insee_records(args.insee_csv.read_bytes(), args.insee_observed_on))
        if args.fixture:
            rows.extend(read_json(ROOT / "fixtures" / f"{args.fixture}.json"))
        print(dump(snapshot(args.as_of, rows, load_sources(ROOT / "sources.json"),
                            args.view, bool(args.fixture))), end="")
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"tourism: {error}", file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
