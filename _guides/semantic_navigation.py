"""Small editorial graph; only same-language, selected canonical owners can link."""
from collections import defaultdict
from html import escape

from pipeline import check
from routes import LOCALES

LABELS = {
    "en": ("Related ways to plan this trip", "Choose by what you want to see"),
    "fr": ("Pour préparer une sortie complémentaire", "Choisir selon ce que vous voulez voir"),
}


def localized(record):
    check(set(record) == set(LOCALES) and all(isinstance(v, str) and v.strip() for v in record.values()),
          "Semantic copy must include English and French")
    return record


def registry(graph):
    check(graph["version"] == 1, "Unknown semantic graph version")
    known = defaultdict(set)
    for category, members in graph["concepts"].items():
        check(isinstance(members, list) and members and len(set(members)) == len(members), "Invalid semantic concept members")
        for member in members:
            known[member].add(category)
    for a, b in graph["context_pairs"]:
        check(a != b and a in known and b in known, "Unknown or self-reference in semantic edge")
        check(known[a] & known[b], "Invalid semantic edge")
    return known


def inject(graph, selected):
    """Return conditional hub and a sparse map of bounded contextual link blocks."""
    known = registry(graph)
    active = {family["id"]: family for family, _ in selected}
    existing = {family["id"]: copy for family, copy in selected}
    hubs = []
    for hub in graph["hubs"]:
        hub_id = hub["id"]
        cards = hub["decisions"]
        owners = [card["owner"] for card in cards]
        check(len(set(owners)) == len(owners) >= 5 and all(hub_id in known[owner] for owner in owners),
              "Hub must have five distinct reviewed decision owners")
        check(hub_id not in active and all(hub_id != item[0]["id"] for item in hubs),
              "A semantic hub already owns this intent")
        # A partial preview or missing source family never becomes a thin hub.
        if not set(owners) <= active.keys():
            continue
        family = {"id": hub_id, "intent": hub["intent"], "template": "travel",
                  "parent": "/about.html", "locales": hub["locales"],
                  "approval": {"content_reviewed": True, "index_release": False}}
        grouped = {lang: f'<section><h2>{LABELS[lang][1]}</h2><ul class="comparison-cards">' + "".join(
            f'<li><h3>{escape(localized(card["heading"])[lang])}</h3>'
            f'<p>{escape(localized(card["why"])[lang])}</p>'
            f'<p><a href="{escape(active[card["owner"]]["locales"][lang]["route"], quote=True)}">'
            f'{escape(active[card["owner"]]["locales"][lang]["title"])}</a></p></li>' for card in cards
        ) + "</ul></section>" for lang in LOCALES}
        hubs.append((family, grouped))
    if not hubs:
        return [], {}
    active.update({family["id"]: family for family, _ in hubs})
    neighbors = defaultdict(set)
    observed = set()
    for a, b in graph["context_pairs"]:
        edge = frozenset((a, b))
        check(edge not in observed, "Duplicate semantic edge")
        observed.add(edge)
        if a in active and b in active:
            neighbors[a].add(b)
            neighbors[b].add(a)
    links = {}
    for owner in sorted(neighbors):
        check(len(neighbors[owner]) <= 3, "Context links exceed pilot cap")
        for lang in LOCALES:
            route = active[owner]["locales"][lang]["route"]
            copy = existing.get(owner, {})
            existing_copy = copy.get(lang, "") if isinstance(copy, dict) else ""
            links_for_page = []
            for other in sorted(neighbors[owner]):
                target = active[other]["locales"][lang]
                check(target["route"] != route, "Context canonicals must be distinct")
                if isinstance(existing_copy, str) and f'href="{target["route"]}"' in existing_copy:
                    continue
                links_for_page.append(f'<li><a href="{escape(target["route"], quote=True)}">'
                                      f'{escape(target["title"])}</a></li>')
            if links_for_page:
                links[route] = (f'<section class="semantic-next"><h2>{LABELS[lang][0]}</h2><ul>'
                                + "".join(links_for_page) + "</ul></section>")
    return hubs, links
