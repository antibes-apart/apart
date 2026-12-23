"""Offline 15-day link-review shortlist over the existing exact page-only GSC supplement.

No search, network, provider, credentials, site write, or link publication.
Candidate pairs are review leads, not approved anchors or placement.
"""
import argparse
from datetime import date
from html.parser import HTMLParser
import json
import os
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from measure_cohorts import ROOT, ORIGIN, digest, read_evidence, read_inventory, read_page_only, require

MIN_WEAK_IMPRESSIONS = 5


class Links(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.links = set()
        self.has_base = False
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "base":
            self.has_base = True
        if tag == "a" and isinstance(attrs.get("href"), str):
            self.links.add(attrs["href"])


def scope_sources_current(meta, day):
    if meta.get("current") is not True:
        return False
    groups = meta.get("sources")
    if not isinstance(groups, dict) or not groups:
        return False
    def current(row):
        try:
            return (row.get("current") is True
                    and date.fromisoformat(row["reviewed"]) <= day
                    <= date.fromisoformat(row["expires"]))
        except (ValueError, KeyError, TypeError):
            return False
    return all(isinstance(group, list) and any(current(row) for row in group if isinstance(row, dict))
               for group in groups.values())


def editorial(url, owner, source, root, day):
    """Only guides, same exact evidence owner and unchanged, currently scoped bytes."""
    route = urlsplit(url).path
    if not route.startswith(("/guides/", "/fr/guides/")) or not route.endswith(".html"):
        return "protected-or-non-guide", None
    if not source or source.get("owner") != owner["intent_owner"] or source.get("language") != owner["language"]:
        return "source-owner-mismatch", None
    if not scope_sources_current(source, day):
        return "source-scope-not-current", None
    file = root / route.lstrip("/")
    try:
        # Even a trusted inventory cannot authorize opening a path outside the checkout.
        if not file.resolve().is_relative_to(root.resolve()) or file.is_symlink():
            return "source-path-not-verifiable", None
        raw = file.read_bytes()
        if digest(raw) != source.get("sha256"):
            return "source-bytes-changed", None
        parsed = Links(raw.decode("utf-8"))
        if parsed.has_base:
            return "source-link-base-ambiguous", None
    except (OSError, UnicodeError, ValueError):
        return "source-bytes-unavailable", None
    links = set()
    for href in parsed.links:
        try:
            absolute = urlsplit(urljoin(url, href))
            if absolute.scheme == "https" and absolute.netloc == urlsplit(ORIGIN).netloc:
                links.add(ORIGIN + (absolute.path or "/"))
        except ValueError:
            continue
    return "review-eligible", links


def shortlist(report, owners, windows, day, root=ROOT):
    # No substitute query/page/country metrics when the dedicated byPage export is absent.
    if windows is None:
        return {"schema": "apart-link-review/1", "status": "page-only-evidence-unavailable",
                "authority": [], "weak": [], "candidate_pairs": [],
                "observed_current_pages": None, "missing_current_pages": None,
                "interpretation": "No authority or weak-page ranking established; empty lists are not observed zero."}
    current = windows["current"]
    previous = windows["previous"]
    require(current.get("truncated") is False and previous.get("truncated") is False,
            "Incomplete page-only window")
    require(day >= date.fromisoformat(current["scope"]["endDate"]), "Review predates observed data")
    source_pages = report["data"]["pages"]
    metrics = {url: current["pages"].get(url) for url in owners}
    observed = [url for url, row in metrics.items() if row is not None]
    authority = sorted((url for url in observed if metrics[url]["clicks"] > 0),
                       key=lambda url: (-metrics[url]["clicks"], -metrics[url]["impressions"], url))[:10]
    weak = sorted((url for url in observed
                   if metrics[url]["impressions"] >= MIN_WEAK_IMPRESSIONS and 8 <= metrics[url]["position"] <= 30),
                  key=lambda url: (-metrics[url]["impressions"], metrics[url]["position"], url))[:15]
    eligibility = {url: editorial(url, owners[url], source_pages.get(url), root, day)
                   for url in set(authority) | set(weak)}
    def record(url):
        return dict(canonical=url, language=owners[url]["language"], intent_owner=owners[url]["intent_owner"],
                    current=metrics[url], previous=previous["pages"].get(url),
                    editorial_status=eligibility[url][0])
    def concepts(url):
        return {s for s in owners[url].get("concepts", "").split("|") if s}
    pairs = []
    existing = 0
    for target in weak:
        if eligibility[target][0] != "review-eligible":
            continue
        ranked = []
        for donor in authority:
            if donor == target or owners[donor]["intent_owner"] == owners[target]["intent_owner"]:
                continue
            if (owners[donor]["language"] != owners[target]["language"]
                    or eligibility[donor][0] != "review-eligible"):
                continue
            shared = concepts(donor) & concepts(target)
            if not shared:
                continue
            if target in eligibility[donor][1]:
                existing += 1
                continue
            ranked.append((donor, shared))
        ranked.sort(key=lambda pair: (-len(pair[1]), -metrics[pair[0]]["clicks"],
                                     -metrics[pair[0]]["impressions"], pair[0]))
        for donor, shared in ranked[:3]:
            pairs.append({"weak_page": target, "linking_page": donor, "shared_review_concepts": sorted(shared),
                          "anchor": None, "placement": None, "draft_sentence": None,
                          "status": "requires-exact-rendered-context-and-editorial-review"})
    return {
        "schema": "apart-link-review/1",
        "status": "context-review-candidates" if pairs else "no-qualified-pairs-in-observed-sample",
        "review_as_of": day.isoformat(),
        "periods": {name: {"scope": w["scope"], "unmatched": w["unmatched"]} for name, w in windows.items()},
        "canonical_count": len(owners),
        "observed_current_pages": len(observed), "missing_current_pages": len(owners) - len(observed),
        "authority": [record(url) for url in authority], "weak": [record(url) for url in weak],
        "minimum_weak_impressions": MIN_WEAK_IMPRESSIONS,
        "literal_existing_links_excluded": existing,
        "candidate_pairs": pairs,
        "interpretation": [
            "Page-only observations ranked by clicks (>0) and position 8–30 with at least five impressions; the threshold is a conservative screening floor, not statistical significance.",
            "Missing observations remain null; top ten and fifteen are upper bounds, never a quota. A protected/core page may rank as evidence but cannot generate an editorial pair.",
            "Same-language shared registered editorial concepts are only a topical lead; exact current source and source-byte checks are required. Literal links already visible in committed source are excluded; dynamic/rendered links still require independent current HTML review.",
            "At most three prospective donors per target. No descriptive anchor, placement or sentence is guessed. Review actual rendered text, current official context, reciprocal owner scope and whether a link already exists before proposing any edit.",
            "No indexation, improvement, enquiry or booking attribution; compare equivalent finalized periods after a separately reviewed release."
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--inventory-sha256")
    parser.add_argument("--page-only", type=Path)
    parser.add_argument("--page-storage-commit")
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.resolve().is_relative_to(ROOT), "Output must be outside public checkout")
    require(bool(args.page_only) == bool(args.page_storage_commit), "Page file and commit required")
    require(bool(args.inventory) == bool(args.inventory_sha256), "Inventory and byte pin required")
    raw = args.evidence.read_bytes()
    receipt = json.loads(args.receipt.read_bytes())
    report = read_evidence(raw, receipt)
    if args.page_only:
        require(args.inventory is not None, "Exact inventory required")
        windows = read_page_only(args.page_only.read_bytes(), args.page_storage_commit, receipt, report)
        inv = args.inventory.read_bytes()
        require(digest(inv) == args.inventory_sha256, "Inventory byte pin mismatch")
        owners = read_inventory(inv, (ROOT / "sitemap.xml").read_bytes())
    else:
        require("page_only" not in receipt, "Pinned page-only supplement must be supplied")
        windows, owners = None, {}
    result = shortlist(report, owners, windows, args.as_of)
    result["evidence_sha256"] = digest(raw)
    if windows is not None:
        result["page_only_pin"] = receipt["page_only"]
        result["inventory_sha256"] = args.inventory_sha256
    fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)
        out.write("\n")
    print("Private offline link-review result written.")


if __name__ == "__main__":
    main()
