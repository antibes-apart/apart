"""Build the current bilingual canonical inventory and finalized search evidence."""

import csv
from decimal import Decimal
from math import isfinite
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from datetime import timedelta
from hashlib import sha256
from html import unescape
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from xml.etree import ElementTree

from private import request, valid

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://www.apartantibes.com/"
READONLY = "https://www.googleapis.com/auth/webmasters.readonly"
SITE_ENDPOINT = "https://www.googleapis.com/webmasters/v3/sites/" + quote(SITE, safe="")
QUERIES = {
    "query,page,country": "analytics-query-page-country",
    "page,country": "analytics-page-country",
    "country,device": "analytics-country-device",
    "date": "analytics-date",
}
GOOGLE_HTTP = {400: "400", 401: "401", 403: "403", 404: "404", 429: "429"}


def property_check(headers):
    """Diagnostic only. Never query other properties or retry Search Analytics."""
    try:
        site = request(SITE_ENDPOINT, headers)
        if site.get("siteUrl") != SITE:
            return "unconfirmed"
        return {
            "siteOwner": "verified",
            "siteFullUser": "verified",
            "siteRestrictedUser": "restricted",
            "siteUnverifiedUser": "unverified",
        }.get(site.get("permissionLevel"), "unconfirmed")
    except HTTPError as error:
        return GOOGLE_HTTP.get(error.code, "unconfirmed")
    except Exception:
        return "unconfirmed"


# Reviewed allowed market/query locale pairs from DataForSEO Labs Google country
# list dated 2026-11-02. Scope is Western/Central Europe + Romania, not every
# provider-supported combination. Luxembourg is monitored in GSC but absent
# from this provider CSV; never invent a Luxembourg paid location.
# https://cdn.dataforseo.com/v3/locations/locations_and_languages_dataforseo_labs_2026_11_02.csv
# sha256:4634f2437cca5cd8edb773114dfe6bc9e89864d9b8b5154f246901b09bf8a6b3
MARKETS = {
    code: dict(gsc_country=country, location_code=location, languages=languages)
    for code, country, location, languages in (
        ("AT", "aut", 2040, ("de",)),
        ("BE", "bel", 2056, ("fr", "nl", "de")),
        ("CZ", "cze", 2203, ("cs",)),
        ("FR", "fra", 2250, ("fr",)),
        ("DE", "deu", 2276, ("de",)),
        ("HU", "hun", 2348, ("hu",)),
        ("IE", "irl", 2372, ("en",)),
        ("IT", "ita", 2380, ("it",)),
        ("NL", "nld", 2528, ("nl",)),
        ("PL", "pol", 2616, ("pl",)),
        ("PT", "prt", 2620, ("pt",)),
        ("RO", "rou", 2642, ("ro",)),
        ("SK", "svk", 2703, ("sk",)),
        ("ES", "esp", 2724, ("es",)),
        ("CH", "che", 2756, ("de", "fr", "it")),
        ("GB", "gbr", 2826, ("en",)),
    )
}
# Legacy plans retain same-language evidence and only previously supported
# European defaults. New cross-locale exploration uses expanded reviewed rounds.
LEGACY_MARKETS = {"GB": "en", "IE": "en", "FR": "fr", "BE": "fr", "CH": "fr"}


def canonical_census(day):
    """Reuse the actual current manifest, release inventory and reciprocal checks."""
    with TemporaryDirectory() as work:
        output = Path(work) / "canonical-inventory.csv"
        subprocess.run(
            [sys.executable, "-B", str(ROOT / "_guides/canonical_inventory.py"),
             str(ROOT), str(output), "--as-of", day.isoformat()],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT,
        )
        with output.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
    census = {row["route"]: row for row in rows}
    valid(len(census) == len(rows), "canonical census")
    return census


def inventory(day):
    guides = ROOT / "_guides"
    baseline = canonical_census(day)
    sources = {}
    for file in sorted(guides.glob("*.json")):
        records = json.loads(file.read_text())
        if not isinstance(records, dict) or not isinstance(
            records.get("sources"), dict
        ):
            continue
        for src in records["sources"].values():
            if not isinstance(src, dict):
                continue
            start = src.get("reviewed_on")
            end = src.get("review_until") or src.get("expires_on")
            for url in [src.get("url"), *src.get("urls", {}).values()]:
                if (
                    isinstance(url, str)
                    and url.startswith("https://")
                    and not url.startswith(SITE)
                ):
                    sources.setdefault(url, []).append(
                        dict(
                            source=file.name,
                            reviewed=start,
                            expires=end,
                            current=bool(
                                start and end and start <= day.isoformat() <= end
                            ),
                        )
                    )
    pages = {}
    for loc in ElementTree.parse(ROOT / "sitemap.xml").findall(".//{*}loc"):
        url = loc.text
        valid(url.startswith(SITE) and url not in pages, "sitemap")
        route = url[len(SITE) - 1 :]
        body = (ROOT / (route[1:] or "index.html")).read_bytes()
        html = body.decode("utf-8")
        valid(
            re.findall(r'<link rel="canonical" href="([^"]+)"', html) == [url]
            and "noindex" not in html.lower(),
            "canonical",
        )
        lang = re.search(r'<html lang="(en|fr)"', html)[1]
        title = (
            unescape(re.search(r"<title>(.*?)</title>", html, re.S)[1])
            .split("|")[0]
            .strip()
        )
        links = set(re.findall(r'href="([^"]+)"', unescape(html)))
        refs = {u: sources[u] for u in sorted(links & sources.keys())}
        owner = baseline[route]
        valid(owner["language"] == lang and bool(owner["intent_owner"]), "ownership")
        pages[url] = dict(
            sha256=sha256(body).hexdigest(),
            language=lang,
            intent=title,
            owner=owner["intent_owner"],
            group=owner["intent_group"],
            publication_cohort=owner["publication_cohort"],
            sources=refs,
            current=bool(refs)
            and all(any(s["current"] for s in group) for group in refs.values()),
        )
    valid(set(pages) == {SITE + route.lstrip("/") for route in baseline}, "canonical census")
    return pages


def collect(env, day, mark):
    mark("oauth")
    data = urlencode(
        dict(
            client_id=env["GSC_OAUTH_CLIENT_ID"],
            client_secret=env["GSC_OAUTH_CLIENT_SECRET"],
            refresh_token=env["GSC_OAUTH_REFRESH_TOKEN"],
            grant_type="refresh_token",
            scope=READONLY,
        )
    ).encode()
    grant = request(
        "https://oauth2.googleapis.com/token",
        {"Content-Type": "application/x-www-form-urlencoded"},
        data,
    )
    mark("oauth-scope")
    valid(grant.get("scope", "").split() == [READONLY], "read-only grant required")
    mark("oauth-token")
    token = grant["access_token"]
    valid(
        grant.get("token_type", "").lower() == "bearer"
        and isinstance(token, str)
        and re.fullmatch(r"[!-~]+", token),
        "bearer required",
    )
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    endpoint = SITE_ENDPOINT + "/searchAnalytics/query"
    period = dict(
        startDate=str(day - timedelta(days=31)),
        endDate=str(day - timedelta(days=4)),
        type="web",
        dataState="final",
        rowLimit=600,
    )
    mark("inventory")
    pages = inventory(day)
    tables = {}
    for dims, phase in QUERIES.items():
        mark(phase)
        try:
            response = request(
                endpoint,
                headers,
                json.dumps(dict(period, dimensions=dims.split(","))).encode(),
            )
        except HTTPError as error:
            if error.code in (400, 401, 403, 404):
                mark(phase, property_check(headers))
            raise
        valid(
            isinstance(response, dict) and "error" not in response, "analytics response"
        )
        rows = response.get("rows", [])
        valid(
            isinstance(rows, list) and len(rows) <= period["rowLimit"], "analytics rows"
        )
        tables[dims] = [
            dict(
                keys=r["keys"],
                clicks=int(r["clicks"]),
                impressions=int(r["impressions"]),
                ctr=float(r["ctr"]),
                position=float(r["position"]),
            )
            for r in rows
        ]
    mark("proposals")
    queries = tables["query,page,country"]
    signals = {}
    for row in tables["page,country"]:
        url, country = row["keys"]
        signals.setdefault(url, {})[country] = row["impressions"]
    proposals = []
    for row in queries:
        term, url, country = row["keys"]
        if url in pages:
            proposals.append(
                dict(
                    url=url,
                    seed=term,
                    country=country,
                    basis="query",
                    review_priority=row["impressions"] >= 5
                    and 3 <= row["position"] <= 30,
                )
            )
    # Page demand survives query suppression. Rotate ties across current guide evidence.
    eligible = [u for u, p in pages.items() if p["current"]]
    if eligible:
        offset = day.toordinal() % len(eligible)
        ordered = sorted(
            eligible[offset:] + eligible[:offset],
            key=lambda u: -sum(signals.get(u, {}).values()),
        )
        for url in ordered:
            proposals.append(
                dict(
                    url=url,
                    seed=pages[url]["intent"],
                    basis="guide",
                    countries=signals.get(url, {}),
                )
            )
    mark("analytics-page")
    windows = {
        label: page_window(headers, pages, page_scope(day, offset))
        for label, offset in (("current", 0), ("previous", 28))
    }
    return dict(
        property=SITE,
        period=period,
        tables=tables,
        pages=pages,
        proposals=proposals,
        markets=MARKETS,
        sparse=len(queries) < 10,
    ), dict(property=SITE, windows=windows)


PAGE_LIMIT = 600
PAGE_BATCHES = 5


def page_scope(day, offset):
    return dict(
        startDate=str(day - timedelta(days=31 + offset)),
        endDate=str(day - timedelta(days=4 + offset)),
        dimensions=["page"], aggregationType="byPage",
        dataState="final", type="web", rowLimit=PAGE_LIMIT,
    )


def page_metrics(row):
    clicks, impressions, ctr, position = (
        row[key] for key in ("clicks", "impressions", "ctr", "position")
    )
    valid(all(type(value) in (int, float, Decimal) and isfinite(value)
              for value in (clicks, impressions, ctr, position)), "page numbers")
    valid(0 <= clicks <= impressions and int(clicks) == clicks
          and int(impressions) == impressions and 0 <= ctr <= 1
          and position >= 0, "page metrics")
    return dict(clicks=int(clicks), impressions=int(impressions),
                ctr=float(ctr), position=float(position))


def page_window(headers, pages, scope):
    seen = set()
    observed = {}
    counts = []
    for batch in range(PAGE_BATCHES):
        body = dict(scope, startRow=batch * PAGE_LIMIT)
        response = request(SITE_ENDPOINT + "/searchAnalytics/query", headers,
                           json.dumps(body).encode())
        valid(isinstance(response, dict) and "error" not in response
              and response.get("responseAggregationType") == "byPage", "page scope")
        rows = response.get("rows", [])
        valid(isinstance(rows, list) and len(rows) <= PAGE_LIMIT, "page rows")
        counts.append(len(rows))
        for row in rows:
            keys = row["keys"]
            valid(isinstance(keys, list) and len(keys) == 1
                  and isinstance(keys[0], str) and keys[0].startswith(SITE)
                  and keys[0] not in seen, "page key")
            url = keys[0]
            seen.add(url)
            metrics = page_metrics(row)
            if url in pages:
                observed[url] = metrics
        if len(rows) < PAGE_LIMIT:
            break
    return dict(scope=scope, batch_rows=counts, truncated=counts[-1] == PAGE_LIMIT,
                unmatched=len(seen) - len(observed),
                pages={url: observed.get(url) for url in pages})
