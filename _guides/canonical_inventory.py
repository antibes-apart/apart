"""Audit canonical intent/language/cohort from a committed site export, not search data."""
import argparse
from collections import Counter
import csv
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

from build import ORIGIN, site_manifest
from guide_discovery import group_register
from pipeline import check
from semantic_navigation import registry

FIELDS = ("route", "language", "intent_owner", "intent_group", "publication_cohort", "concepts")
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


class Canonical(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.language, self.links, self.robots = None, [], []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "html":
            self.language = values.get("lang")
        if tag == "link" and values.get("rel") == "canonical":
            self.links.append(values.get("href"))
        if tag == "meta" and values.get("name") == "robots":
            self.robots.append(values.get("content", "").casefold())


def construct(directory):
    manifest = site_manifest()
    groups, known = group_register(), registry(manifest["semantic_navigation"])
    paths = dict(CORE)

    def put(owner, locale, path, cohort):
        check(path not in paths, f"Two canonicals claim {path}")
        group = "beaches" if owner == "public-beach-comparison" else groups[owner]
        paths[path] = (owner, locale, group, cohort)

    for family in manifest["families"]:
        for locale, page in family["locales"].items():
            put(family["id"], locale, page["route"], EARLY[family["template"]])
    for cohort in ("festive", "cannes", "annual", "winter", "travel"):
        versions = manifest[cohort + "_release"]["routes"]
        for owner, pair in versions.items():
            for locale, route in pair.items():
                label = EXPLICIT_DAY_TRIP_RELEASE.get(owner, cohort)
                if label == "travel":
                    label = "travel-" + manifest["travel_guides"]["guides"][owner]["cohort"].lower()
                put(owner, locale, route, label)
    seen = set()
    rows = []
    for loc in ElementTree.parse(directory / "sitemap.xml").findall(".//{*}loc"):
        url = str(loc.text)
        route = urlsplit(url).path or "/"
        check(url == ORIGIN + route and route not in seen and route in paths, f"Unmapped, foreign or duplicate sitemap URL {url}")
        seen.add(route)
        owner, locale, group, cohort = paths[route]
        file = directory / (route.lstrip("/") or "index.html")
        page = Canonical(file)
        check(page.language == locale and page.links == [url] and not any("noindex" in rule for rule in page.robots),
              f"Canonical, language or indexability mismatch {route}")
        rows.append((route, locale, owner, group, cohort, "|".join(sorted(known.get(owner, ())))))
    check(seen == paths.keys(), f"Published intent manifest does not equal baseline ({sorted(paths.keys() - seen)})")
    return sorted(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = construct(args.baseline)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"{len(rows)} exact canonicals; {dict(Counter(row[1] for row in rows))}; {dict(Counter(row[3] for row in rows))}")


if __name__ == "__main__":
    main()
