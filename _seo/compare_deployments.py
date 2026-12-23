"""Offline comparison of two exact Apart Pages render proofs.

This does not fetch manifests, inspect origin, renew sources, change a site, or
attribute a render-only difference to expiry (or any other cause).
"""

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://www.apartantibes.com"
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX40 = re.compile(r"[0-9a-f]{40}")
MAX_BYTES = 2_000_000


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(obj, keys):
    return isinstance(obj, dict) and set(obj) == set(keys)


def positive_int(n):
    return type(n) is int and n > 0


def is_hex(value, regexp):
    return isinstance(value, str) and regexp.fullmatch(value) is not None


def timestamp(value):
    require(isinstance(value, str) and value.endswith("Z"), "UTC timestamp required")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError("Invalid UTC timestamp") from exc


def canonical(url):
    if not isinstance(url, str) or not url.startswith(ORIGIN + "/"):
        return False
    try:
        u = urlsplit(url)
        return (u.scheme == "https" and u.netloc == "www.apartantibes.com"
                and not u.query and not u.fragment
                and re.fullmatch(r"/(?:[a-z0-9_-]+/)*[a-z0-9_-]+\.html|/", u.path) is not None)
    except ValueError:
        return False


def source_url(url):
    if not isinstance(url, str):
        return False
    try:
        u = urlsplit(url)
        return u.scheme == "https" and bool(u.netloc) and not u.username and not u.password
    except ValueError:
        return False


def non_duplicate_object(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "Duplicate JSON key")
        out[key] = value
    return out


def read_manifest(raw, pin, commit, run, attempt):
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES, "Invalid manifest byte length")
    require(is_hex(pin, HEX64) and digest(raw) == pin, "Manifest byte pin mismatch")
    require(is_hex(commit, HEX40) and positive_int(run) and positive_int(attempt), "Deployment identity required")
    m = json.loads(raw, object_pairs_hook=non_duplicate_object)
    require(exact(m, {"schema", "deployment", "artifact", "build", "pages", "sitemap_sha256"})
            and m["schema"] == "apart-pages-render/1", "Unexpected manifest schema")
    require(m["deployment"] == dict(commit=commit, run=run, attempt=attempt)
            and positive_int(m["deployment"]["run"]) and positive_int(m["deployment"]["attempt"]),
            "Wrong deployment identity")
    a, b = m["artifact"], m["build"]
    require(exact(a, {"created_at", "digest", "id", "size_in_bytes"})
            and positive_int(a["id"]) and positive_int(a["size_in_bytes"])
            and isinstance(a["digest"], str)
            and a["digest"].startswith("sha256:") and is_hex(a["digest"][7:], HEX64),
            "Invalid artifact metadata")
    require(exact(b, {"completed_at", "id", "started_at"}) and positive_int(b["id"]),
            "Invalid build metadata")
    require(timestamp(b["started_at"]) <= timestamp(a["created_at"]) <= timestamp(b["completed_at"]),
            "Artifact outside exact build window")
    require(is_hex(m["sitemap_sha256"], HEX64), "Invalid sitemap pin")
    pages = m["pages"]
    require(isinstance(pages, dict) and 0 < len(pages) <= 5000 and all(canonical(u) for u in pages),
            "Invalid canonical inventory")
    for url, page in pages.items():
        require(exact(page, {"source_sha256", "rendered_sha256", "language", "alternates", "linked_sources"}),
                "Invalid page fields")
        require(is_hex(page["source_sha256"], HEX64) and is_hex(page["rendered_sha256"], HEX64),
                "Invalid page digest")
        lang, alt, links = page["language"], page["alternates"], page["linked_sources"]
        require(lang in ("en", "fr") and isinstance(alt, dict) and set(alt) <= {"en", "fr"}
                and all(canonical(u) and u in pages for u in alt.values()), "Invalid locale alternates")
        # A supplied self-locale must match this owner. Empty maps are valid for
        # older single-language pages in the actual capture format.
        require(lang not in alt or alt[lang] == url, "Invalid self-locale")
        require(isinstance(links, list) and all(source_url(u) for u in links)
                and len(set(links)) == len(links), "Invalid linked source URLs")
    return m


def compare(before, after):
    require(before["deployment"] != after["deployment"], "Same deployment proof")
    require(timestamp(before["build"]["completed_at"]) <= timestamp(after["build"]["started_at"]),
            "Reverse or overlapping build order")
    old, new = before["pages"], after["pages"]
    rows = []
    counts = dict(added=0, removed=0, source_changed=0, render_only=0, metadata_only=0, unchanged=0)
    for url in sorted(set(old) | set(new)):
        if url not in old:
            kind, changed = "added", []
        elif url not in new:
            kind, changed = "removed", []
        else:
            changed = sorted(k for k in old[url] if old[url][k] != new[url][k])
            kind = ("source_changed" if "source_sha256" in changed else
                    "render_only" if "rendered_sha256" in changed else
                    "metadata_only" if changed else "unchanged")
        counts[kind] += 1
        if changed or kind in ("added", "removed"):
            route = urlsplit(url).path
            row = dict(canonical=url, classification=kind, changed_fields=changed,
                       guide=route.startswith(("/guides/", "/fr/guides/")))
            if "linked_sources" in changed:
                row["linked_source_count_delta"] = len(new[url]["linked_sources"]) - len(old[url]["linked_sources"])
                row["linked_sources_added"] = sorted(set(new[url]["linked_sources"]) - set(old[url]["linked_sources"]))
                row["linked_sources_removed"] = sorted(set(old[url]["linked_sources"]) - set(new[url]["linked_sources"]))
            rows.append(row)
    return dict(schema="apart-render-delta/1", before=before["deployment"], after=after["deployment"],
                before_count=len(old), after_count=len(new), counts=counts,
                sitemap_unchanged=before["sitemap_sha256"] == after["sitemap_sha256"],
                changes=rows,
                interpretation=[
                    "Source change and rendered change are independent observations; source changes take classification precedence.",
                    "Render-only means unchanged committed page source but differing rendered bytes. It does not identify a cause; independently inspect build date, renderer and exact source expiry.",
                    "Metadata-only is separately flagged for review, not assumed a content change.",
                    "A pinned deployment comparison is not origin availability, protected-feature behavior, source freshness, indexing or traffic attribution."
                ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for side in ("before", "after"):
        parser.add_argument("--" + side, type=Path, required=True)
        parser.add_argument("--" + side + "-sha256", required=True)
        parser.add_argument("--" + side + "-commit", required=True)
        parser.add_argument("--" + side + "-run", type=int, required=True)
        parser.add_argument("--" + side + "-attempt", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.resolve().is_relative_to(ROOT), "Output must be outside public checkout")
    inputs = []
    for side in ("before", "after"):
        raw = getattr(args, side).read_bytes()
        inputs.append(read_manifest(raw, getattr(args, side + "_sha256"),
                                    getattr(args, side + "_commit"), getattr(args, side + "_run"),
                                    getattr(args, side + "_attempt")))
    result = compare(*inputs)
    result["manifest_sha256"] = {"before": args.before_sha256, "after": args.after_sha256}
    fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)
        file.write("\n")
    print("Private deployment delta written.")


if __name__ == "__main__":
    main()
