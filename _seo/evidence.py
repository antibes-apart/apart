"""Build the current bilingual canonical inventory and finalized search evidence."""

import csv
import json
import re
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


MARKETS = {
    "GB": ("gbr", "en", 2826),
    "IE": ("irl", "en", 2372),
    "FR": ("fra", "fr", 2250),
    "BE": ("bel", "fr", 2056),
    "CH": ("che", "fr", 2756),
    "US": ("usa", "en", 2840),
    "CA": ("can", "en", 2124),
    "AU": ("aus", "en", 2036),
}


def inventory(day):
    guides = ROOT / "_guides"
    with (guides / "canonical-intent-pr44.csv").open() as f:
        baseline = {r["route"]: r for r in csv.DictReader(f)}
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
        old = baseline.get(route, {})
        pages[url] = dict(
            sha256=sha256(body).hexdigest(),
            language=lang,
            intent=title,
            owner=old.get("intent_owner", route),
            group=old.get("intent_group", "stay planning"),
            sources=refs,
            current=bool(refs)
            and all(any(s["current"] for s in group) for group in refs.values()),
        )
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
    return dict(
        property=SITE,
        period=period,
        tables=tables,
        pages=pages,
        proposals=proposals,
        markets=MARKETS,
        sparse=len(queries) < 10,
    )
