"""Offline-only cohort measurement: join an exact private GSC receipt to a current canonical CSV.

No network, credential, upload, workflow dispatch, or repository write is performed.
"""
import argparse
from collections import defaultdict
import csv
from datetime import date
from hashlib import sha256
import io
import json
import os
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://www.apartantibes.com"
PROPERTY = ORIGIN + "/"
LABELS = ("next60_enrichment_cohort", "next60_link_cohort", "followup50_cohort")
TABLES = {
    "query,page,country": 3,
    "page,country": 2,
    "country,device": 2,
    "date": 1,
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(blob):
    return sha256(blob).hexdigest()


def read_evidence(blob, receipt):
    report = json.loads(blob)
    pin = receipt["evidence"]
    require(pin["file"] == "evidence.json" and pin["bytes"] == len(blob)
            and pin["sha256"] == digest(blob), "Evidence byte pin mismatch")
    require(report["identity"] == receipt["identity"]
            and report["identity"]["schema"] == "apart/1", "Evidence identity mismatch")
    data = report["data"]
    period = data["period"]
    require(data["property"] == PROPERTY and period["dataState"] == "final"
            and period["type"] == "web", "Expected finalized Apart web evidence")
    start, end = (date.fromisoformat(period[k]) for k in ("startDate", "endDate"))
    require((end-start).days == 27 and 0 < period["rowLimit"] <= 600, "Unexpected evidence window")
    for dims, expected in TABLES.items():
        seen = set()
        rows = data["tables"][dims]
        require(isinstance(rows, list) and len(rows) <= period["rowLimit"], "Table row limit")
        for row in rows:
            keys = tuple(row["keys"])
            require(len(keys) == expected and all(isinstance(s, str) and s for s in keys)
                    and keys not in seen, "Duplicate or malformed metric keys")
            seen.add(keys)
            require(type(row["clicks"]) is int and type(row["impressions"]) is int
                    and 0 <= row["clicks"] <= row["impressions"], "Invalid counts")
            require(isinstance(row["position"], (int, float)) and 0 <= row["position"] <= 10000,
                    "Invalid observed position")
            if dims == "date":
                require(start <= date.fromisoformat(keys[0]) <= end, "Date outside observation window")
    return report


def read_inventory(blob, sitemap_blob):
    expected = [n.text for n in ElementTree.fromstring(sitemap_blob).findall(".//{*}loc")]
    require(len(expected) == len(set(expected)), "Duplicate sitemap routes")
    rows = list(csv.DictReader(io.StringIO(blob.decode("utf-8"))))
    owners = {}
    for row in rows:
        path = row["route"]
        url = ORIGIN + path
        require(path.startswith("/") and not path.startswith("//") and url not in owners
                and row["language"] in {"en", "fr"} and row["intent_owner"]
                and all(field in row for field in LABELS), "Malformed canonical inventory row")
        owners[url] = row
    require(set(owners) == set(expected), "Canonical inventory and sitemap differ")
    return owners


def aggregate(rows):
    if not rows:
        return None
    clicks = sum(row["clicks"] for row in rows)
    impressions = sum(row["impressions"] for row in rows)
    return dict(clicks=clicks, impressions=impressions,
                ctr=clicks/impressions if impressions else None,
                impression_weighted_position=sum(row["position"]*row["impressions"] for row in rows)/impressions
                if impressions else None, returned_rows=len(rows))


def summarize(report, owners):
    data = report["data"]
    tables = data["tables"]
    period = data["period"]
    page_rows, query_rows = defaultdict(list), defaultdict(list)
    unmatched = {"page_country": 0, "query_page_country": 0}
    for row in tables["page,country"]:
        url, _ = row["keys"]
        if url in owners:
            page_rows[url].append(row)
        else:
            unmatched["page_country"] += 1
    for row in tables["query,page,country"]:
        _, url, _ = row["keys"]
        if url in owners:
            query_rows[url].append(row)
        else:
            unmatched["query_page_country"] += 1
    pages = []
    cohort_pages = defaultdict(set)
    for url, owner in sorted(owners.items()):
        for label in LABELS:
            if owner[label]:
                cohort_pages[(label, owner[label])].add(url)
        pages.append({
            "canonical": url, "language": owner["language"], "intent_owner": owner["intent_owner"],
            "publication_cohort": owner["publication_cohort"],
            **{label: owner[label] or None for label in LABELS},
            "page_country_observed": aggregate(page_rows[url]),
            "country_rows": sorted(page_rows[url], key=lambda row: row["keys"]),
            "query_observed": aggregate(query_rows[url]),
            "query_country_rows": sorted(query_rows[url], key=lambda row: row["keys"]),
            "indexation": None,
        })
    cohorts = {}
    for (label, name), urls in sorted(cohort_pages.items()):
        observed = [row for url in urls for row in page_rows[url]]
        cohorts.setdefault(label, {})[name] = {
            "canonical_count": len(urls),
            "pages_with_returned_page_country_rows": sum(bool(page_rows[u]) for u in urls),
            "pages_without_returned_page_country_rows": sum(not page_rows[u] for u in urls),
            "pages_with_returned_query_rows": sum(bool(query_rows[u]) for u in urls),
            "observed_page_country": aggregate(observed),
            "indexation": None,
        }
    historical = set(data.get("pages", {}))
    return {
        "schema": "apart-cohort-measurement/1",
        "source_identity": report["identity"],
        "period": period,
        "canonical_count": len(owners),
        "source_inventory": {
            "source_canonical_count": len(historical) if historical else None,
            "overlap_with_current": len(historical & owners.keys()) if historical else None,
            "current_only": len(owners.keys() - historical) if historical else None,
            "source_only": len(historical - owners.keys()) if historical else None,
        },
        "coverage": {dims: {"returned_rows": len(tables[dims]),
                             "possibly_truncated": len(tables[dims]) >= period["rowLimit"]}
                     for dims in TABLES},
        "unmatched_rows": unmatched,
        "sitewide_date_observed": aggregate(tables["date"]),
        "sitewide_country_device_rows": tables["country,device"],
        "page_device_metrics": None,
        "observed_page_country_all_returned": aggregate(tables["page,country"]),
        "observed_query_page_country_all_returned": aggregate(tables["query,page,country"]),
        "pages": pages,
        "cohorts": cohorts,
        "indexation": None,
        "inquiries": None,
        "confirmed_orders": None,
        "interpretation": [
            "Counts are from separate returned tables; never add them across dimensions.",
            "Missing page or query rows may reflect suppression, sampling or no observed data; null is not zero.",
            "Country-device is site-wide; no page-device dimension was collected.",
            "Cohort labels describe editorial releases, not causation or confirmed indexing. Cohorts may overlap.",
            "A pre-publication observation window is a baseline, not a result of later changes.",
        ],
    }


def read_page_only(blob, commit, receipt, report):
    from evidence import PAGE_BATCHES, PAGE_LIMIT, page_metrics, page_scope
    from private import receipt as make_pin

    from dispatch import SHA

    require(SHA.fullmatch(receipt["evidence"]["storage_commit"])
            and SHA.fullmatch(report["identity"]["commit"])
            and report["identity"]["date"] == report["identity"]["cycle"]
            and report["identity"]["attempt"] == 1, "Page source mismatch")
    require(make_pin("page-only.json", commit, blob) == receipt["page_only"],
            "Page byte pin mismatch")
    supplement = json.loads(blob)
    identity = report["identity"]
    require(supplement["identity"] == identity == receipt["identity"]
            and supplement["data"]["property"] == PROPERTY, "Page identity mismatch")
    day = date.fromisoformat(identity["cycle"])
    windows = supplement["data"]["windows"]
    require(set(windows) == {"current", "previous"}, "Page windows")
    for label, offset in (("current", 0), ("previous", 28)):
        window = windows[label]
        scope = page_scope(day, offset)
        require(window["scope"] == scope, "Page scope mismatch")
        if not offset:
            require(all(report["data"]["period"][key] == scope[key]
                        for key in ("startDate", "endDate")), "Cycle mismatch")
        counts = window["batch_rows"]
        require(isinstance(counts, list) and 1 <= len(counts) <= PAGE_BATCHES
                and all(type(n) is int and n == PAGE_LIMIT for n in counts[:-1])
                and type(counts[-1]) is int and 0 <= counts[-1] < PAGE_LIMIT
                and window["truncated"] is False, "Incomplete page window")
        pages = window["pages"]
        require(set(pages) == set(report["data"]["pages"]), "Page inventory mismatch")
        observed = [row for row in pages.values() if row is not None]
        require(type(window["unmatched"]) is int and window["unmatched"] >= 0
                and len(observed) + window["unmatched"] == sum(counts)
                and all(page_metrics(row) == row for row in observed), "Page coverage")
    return windows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--page-only", type=Path)
    parser.add_argument("--page-storage-commit")
    args = parser.parse_args()
    require(bool(args.page_only) == bool(args.page_storage_commit), "Page file and commit required")
    require(not args.output.resolve().is_relative_to(ROOT), "Output must be outside public checkout")
    inventory = args.inventory.read_bytes()
    require(digest(inventory) == args.inventory_sha256, "Inventory byte pin mismatch")
    owners = read_inventory(inventory, (ROOT / "sitemap.xml").read_bytes())
    evidence = args.evidence.read_bytes()
    receipt = json.loads(args.receipt.read_bytes())
    report = read_evidence(evidence, receipt)
    result = summarize(report, owners)
    if args.page_only:
        windows = read_page_only(args.page_only.read_bytes(), args.page_storage_commit,
                                 receipt, report)
        result["page_only_pin"] = receipt["page_only"]
        result["page_only_coverage"] = {
            label: {k: v for k, v in window.items() if k != "pages"}
            for label, window in windows.items()
        }
        for page in result["pages"]:
            page["page_only"] = {
                label: window["pages"].get(page["canonical"])
                for label, window in windows.items()
            }
    result["inventory_sha256"] = digest(inventory)
    result["evidence_sha256"] = digest(evidence)
    # File is private by design; never print query rows or report content.
    fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
        out.write("\n")
    print("Private offline measurement report written.")


if __name__ == "__main__":
    main()
