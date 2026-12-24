"""Audit canonical intent/language/cohort from a committed site export, not search data."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

from build import ORIGIN, build, eligible_data, site_manifest
from guide_discovery import group_register
from pipeline import check, parse_date
from semantic_navigation import registry

FIELDS = ("route", "language", "intent_owner", "intent_group", "publication_cohort", "concepts",
          "intent", "next60_enrichment_cohort", "next60_link_cohort", "followup50_cohort")
CORE = {
    "/": ("home", "en", "accommodation", "core"),
    "/about.html": ("about", "en", "accommodation", "core"),
    "/contact.html": ("contact", "en", "inquiry", "core"),
    "/tools/itinerary.html": ("itinerary-planner", "en", "planning", "tools"),
    "/fr/outils/itineraire.html": ("itinerary-planner", "fr", "planning", "tools"),
    "/tools/holiday-budget.html": ("budget-planner", "en", "planning", "tools"),
    "/fr/outils/budget-vacances.html": ("budget-planner", "fr", "planning", "tools"),
}
EARLY = {"comparison": "beach-comparator", "route-guide": "car-free"}
EXPLICIT_DAY_TRIP_RELEASE = {
    "mougins-museums": "pr40", "haut-de-cagnes-grimaldi": "pr40",
    "menton-garavan-gardens": "pr41",
    "nice-cimiez-museums": "pr42", "beaulieu-cap-ferrat-villas": "pr42",
    "monaco-rocher-visits": "pr43", "roquebrune-castle-cap-moderne": "pr43",
    "cannes-suquet-vieux-port": "pr44", "frejus-roman-cloister": "pr44",
}


NEXT60 = {
    "A": {"lerins", "cannes-suquet-vieux-port", "riviera-ter-day-trips"},
    "B": {"cap-antibes-coastal-path", "antibes-car-or-public-transport"},
    "C": {"antibes-sand-or-pebbles", "public-beach-comparison", "antibes-with-toddlers", "beach-old-town-stay-antibes"},
    "D": {"seven-day-antibes-coast-markets-stay"},
    "E": {"nice-carnival", "mandelieu-mimosa-festival", "antibes-month-4"},
}


NEXT60_F = {"riviera-ter-day-trips", "seven-day-antibes-coast-markets-stay", "antibes-month-2"}
FOLLOWUP50 = {
    "A": {"antibes-vs-nice", "antibes-vs-cannes"},
    "B": {"antibes-season-by-interest", "grasse-expo-rose"},
    "C": {"antibes-vs-juan-les-pins", "antibes-vs-monaco"},
    "D": {"jazz-a-juan", "monte-carlo-masters"},
}


def publication_labels(manifest):
    labels = {}
    for family in manifest["families"]:
        labels[family["id"]] = EARLY[family["template"]]
    for cohort in ("festive", "cannes", "annual", "winter", "travel"):
        for owner in manifest[cohort + "_release"]["routes"]:
            labels[owner] = EXPLICIT_DAY_TRIP_RELEASE.get(owner, cohort)
            if labels[owner] == "travel":
                labels[owner] = "travel-" + manifest["travel_guides"]["guides"][owner]["cohort"].lower()
    for module, collection, label in (
        ("annual_comparisons", "comparisons", "pr47"),
        ("semantic_navigation", "hubs", "pr45"),
        ("stay_decisions", "pages", "pr48"),
        ("event_stay", "pages", "pr51"),
        ("destination_choices", "destinations", "pr53"),
    ):
        for entry in manifest[module][collection]:
            labels[entry["id"]] = label
    for plan in manifest["stay_itineraries"]["plans"]:
        labels[plan["id"]] = ("family-itinerary" if plan["theme"] == "family-car-free" else
                              "pr46" if plan["duration"] in {3, 5} else "pr50")
    labels[manifest["transport_decisions"]["decision"]["id"]] = "pr49"
    labels[manifest["beach_choices"]["page"]["id"]] = "pr52"
    labels[manifest["seasonal_stays"]["page"]["id"]] = "pr54"
    return labels


class Canonical(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.language, self.links, self.robots, self.alternates = None, [], [], {}
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "html":
            self.language = values.get("lang")
        if tag == "link" and values.get("rel") == "canonical":
            self.links.append(values.get("href"))
        if tag == "link" and values.get("rel") == "alternate" and values.get("hreflang"):
            locale = values["hreflang"]
            check(locale not in self.alternates, "Duplicate hreflang")
            self.alternates[locale] = values.get("href")
        if tag == "meta" and values.get("name") == "robots":
            self.robots.append(values.get("content", "").casefold())


def construct(directory, as_of=None):
    """Use the same selected families that produced the committed release, never guessed slugs."""
    manifest = site_manifest()
    as_of = as_of or datetime.now(ZoneInfo("Europe/Paris")).date()
    groups, known = group_register(), registry(manifest["semantic_navigation"])
    selected = []
    with TemporaryDirectory() as tmp:
        build(Path(tmp) / "release", manifest, eligible_data(as_of), release_requested=True, inventory=selected)
    labels = publication_labels(manifest)
    paths = {route: (*record, record[0], "") for route, record in CORE.items()}
    paired = {}
    enrich = {owner: name for name, owners in NEXT60.items() for owner in owners}
    followup = {owner: name for name, owners in FOLLOWUP50.items() for owner in owners}
    for family in selected:
        owner = family["id"]
        check(owner in labels, f"Missing publication history for released owner {owner}")
        pair = {lang: ORIGIN + page["route"] for lang, page in family["locales"].items()}
        paired.update({page["route"]: pair for page in family["locales"].values()})
        for locale, page in family["locales"].items():
            route = page["route"]
            check(route not in paths, f"Two canonicals claim {route}")
            group = "beaches" if owner == "public-beach-comparison" else groups.get(owner, "other")
            paths[route] = (owner, locale, group, labels[owner], family["intent"], enrich.get(owner, ""))
    seen = set()
    rows = []
    for loc in ElementTree.parse(directory / "sitemap.xml").findall(".//{*}loc"):
        url = str(loc.text)
        route = urlsplit(url).path or "/"
        check(url == ORIGIN + route and route not in seen and route in paths, f"Unmapped, foreign or duplicate sitemap URL {url}")
        seen.add(route)
        owner, locale, group, cohort, intent, next60 = paths[route]
        file = directory / (route.lstrip("/") or "index.html")
        page = Canonical(file)
        check(page.language == locale and page.links == [url] and not any("noindex" in rule for rule in page.robots),
              f"Canonical, language or indexability mismatch {route}")
        if route in paired:
            check(all(page.alternates.get(lang) == target for lang, target in paired[route].items()),
                  f"Missing reciprocal locale alternate {route}")
        rows.append((route, locale, owner, group, cohort, "|".join(sorted(known.get(owner, ()))), intent, next60,
                     "F" if owner in NEXT60_F else "", followup.get(owner, "")))
    check(seen == paths.keys(), f"Published intent manifest does not equal baseline ({sorted(paths.keys() - seen)})")
    return sorted(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--as-of", type=parse_date, help="Local date of the release being audited")
    args = parser.parse_args()
    rows = construct(args.baseline, args.as_of)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"{len(rows)} exact canonicals; {dict(Counter(row[1] for row in rows))}; {dict(Counter(row[3] for row in rows))}")


if __name__ == "__main__":
    main()
