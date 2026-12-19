"""Compare verified editions internally; ship enduring comparison decisions, not expiring dates."""
from datetime import timedelta
from html import escape
from urllib.parse import urlsplit

from pipeline import check, parse_date
from routes import ID, LOCALES
from semantic_navigation import localized

ORGANIZERS = {
    "voiles-antibes": {"www.voilesdantibes.com"},
    "monaco-grand-prix": {"acm.mc"},
}
HEADINGS = {
    "en": ("Compare the organisers’ event windows", "Which plan fits your trip?", "Check before booking"),
    "fr": ("Comparer les périodes annoncées par les organisateurs", "Quel programme convient à votre séjour ?", "À vérifier avant de réserver"),
}


def official_url(key, value):
    url = urlsplit(value)
    check(url.scheme == "https" and url.netloc in ORGANIZERS.get(key, set()) and not url.fragment,
          f"{key}: evidence must link directly to the approved organizer")
    return value


def inclusive_overlap(left, right):
    start, end = max(left[0], right[0]), min(left[1], right[1])
    return (start, end) if start <= end else None


def choose(config, annual_events, selected, as_of):
    check(set(config) == {"version", "comparisons"} and config["version"] == 1, "Invalid event-comparison schema")
    records = {e["id"]: e for e in annual_events["events"]}
    published = {p["id"]: p for p, _ in selected}
    pages, metadata, seen = [], {}, set()
    for c in config["comparisons"]:
        key, events = c["id"], c["events"]
        check(ID.fullmatch(key) and key not in published and key not in metadata and len(events) == 2,
              "Invalid or duplicate event comparison")
        pair = frozenset(e["id"] for e in events)
        check(len(pair) == 2 and pair not in seen and pair <= records.keys(), "Duplicate or unknown comparison owners")
        seen.add(pair)
        reviewed, reviewed_until = map(parse_date, (c["reviewed_on"], c["review_until"]))
        check(timedelta(0) <= reviewed_until - reviewed <= timedelta(days=30), f"{key}: invalid review period")
        ranges = []
        sources = []
        synced = True
        for e in events:
            base = records[e["id"]]
            dates = tuple(map(parse_date, e["window"]))
            check(len(dates) == 2 and reviewed <= dates[0] <= dates[1]
                  and all(d.year == c["edition"] for d in dates), f"{key}: invalid edition window")
            sources.append(official_url(e["id"], e["official"]))
            ranges.append(dates)
            # If an upstream event's edition dates changed, refuse to report current dated evidence
            # until the comparison is re-reviewed. Evergreen public advice never contains dates.
            synced = synced and e["window"] == base["dates"]
        overlap = inclusive_overlap(*ranges)
        relation = c["relation"]
        check(relation in {"overlap", "separate"} and (overlap is not None) == (relation == "overlap"),
              f"{key}: configured comparison does not match the edition windows")
        gap = None if overlap else (max(r[0] for r in ranges) - min(r[1] for r in ranges)).days - 1
        check(reviewed_until <= min(r[1] for r in ranges), f"{key}: review outlasts edition")
        current = synced and reviewed <= as_of <= reviewed_until
        metadata[key] = {"edition_reviewed": c["edition"], "evidence_current": current,
                         "review_until": c["review_until"], "public_dates": False,
                         "relation": relation if current else None, "between_days": gap if current else None,
                         "overlap": [d.isoformat() for d in overlap] if current and overlap else None}
        if not pair <= published.keys():
            continue
        for field in ("opening", "verification"):
            check(len(set(localized(c[field]).values())) == 2, f"{key}: missing locale-specific text")
        check(len(c["choices"]) >= 2, f"{key}: distinct trip decisions required")
        for choice in c["choices"]:
            for field in ("title", "detail"):
                check(len(set(localized(choice[field]).values())) == 2, f"{key}: missing localized decision")
        content = {}
        for lang in LOCALES:
            compare, options, verify = HEADINGS[lang]
            source_label = "organisateur" if lang == "fr" else "organiser"
            event_links = []
            for e, url in zip(events, sources):
                p = published[e["id"]]["locales"][lang]
                event_links.append(f'<li><a href="{escape(p["route"], quote=True)}">{escape(p["title"])}</a>'
                                   f' · <a href="{escape(url, quote=True)}">{source_label}: {escape(records[e["id"]]["name"])}</a></li>')
            decisions = "".join(f'<h3>{escape(d["title"][lang])}</h3><p>{escape(d["detail"][lang])}</p>'
                                for d in c["choices"])
            content[lang] = (
                f'<section class="event-comparison"><h2>{compare}</h2><p>{escape(c["opening"][lang])}</p>'
                '<ul>' + "".join(event_links) + '</ul></section>'
                f'<section><h2>{options}</h2>{decisions}</section>'
                f'<section><h2>{verify}</h2><p>{escape(c["verification"][lang])}</p></section>'
            )
        family = {"id": key, "intent": f"{key}-event-window-visit-comparison",
                  "template": "travel", "parent": "/about.html", "locales": c["locales"],
                  "approval": {"content_reviewed": True, "index_release": False}}
        pages.append((family, content))
    return pages, metadata
