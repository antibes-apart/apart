"""Bilingual winter guides, with a static comparison on the Nice planning page."""
from html import escape
from itertools import combinations

import festive
from pipeline import check

GROUPS = ("carnival", "flowers", "motorsport")
ACTIVE = {"running", "upcoming"}
COPY = {
    "en": {"compare": "Compare winter festival dates", "types": "Browse by festival type",
           "carnival": "Carnival", "flowers": "Flowers and citrus", "motorsport": "Motorsport",
           "overlap": "Overlapping edition dates", "none": "No verified overlap to show.",
           "disclaimer": "Overlaps compare entire programmes. Individual sessions may differ.",
           "choose": "Choose your visit", "route": "Getting there and back from Antibes",
           "programme": "Official programme", "return": "Check the dated return journey",
           "return-note": "Check the full return including any last bus or onward transfer. Event dates do not confirm transport service.",
           "planner": "Build your itinerary", "stale": "Directions need rechecking against the operator.",
           "detail": "Open the visit guide", "programme-note": "Dates belong to the listed programme or activity. Ticket information reflects the source review and can change."},
    "fr": {"compare": "Comparer les dates des fêtes d’hiver", "types": "Parcourir par type de fête",
           "carnival": "Carnaval", "flowers": "Fleurs et agrumes", "motorsport": "Sport automobile",
           "overlap": "Dates d’éditions qui se chevauchent", "none": "Aucun chevauchement vérifié à afficher.",
           "disclaimer": "Les chevauchements concernent les programmes complets. Les séances peuvent différer.",
           "choose": "Choisir votre visite", "route": "Aller et retour depuis Antibes",
           "programme": "Programme officiel", "return": "Vérifier le retour à votre date",
           "return-note": "Vérifiez le retour complet, y compris le dernier bus ou la correspondance. Les dates des fêtes ne garantissent pas les transports.",
           "planner": "Composer votre itinéraire", "stale": "Le trajet est à revérifier auprès de l’opérateur.",
           "detail": "Ouvrir le guide de visite", "programme-note": "Les dates concernent le programme ou l’activité indiquée. Consultez la billetterie, dont l’état peut évoluer."},
}


def read(raw):
    sources, events = festive.load(raw)
    records = {entry["id"]: entry for entry in raw["events"]}
    check(raw["landing"] in records and all(event.locales for event in events), "Missing winter comparison owner")
    for record in records.values():
        check(record["category"] in GROUPS and record["return_source"] in sources,
              "Unverified winter category or return route")
    return sources, events, records


def families(raw):
    _, events, _ = read(raw)
    return [festive.family(event.id, event.locales) for event in events]


def overlap(events, as_of):
    current = [event for event in events if event.edition.state(as_of) in ACTIVE]
    ranges = []
    for first, second in combinations(current, 2):
        a, b = first.edition.parts[0], second.edition.parts[0]
        start, end = max(a.start, b.start, as_of), min(a.end, b.end)
        if start <= end:
            ranges.append((start, end, first.city, second.city))
    return sorted(ranges)


def compare(events, records, visible, locale, as_of, landing):
    t = COPY[locale]
    labels = festive.COPY[locale]
    selected = [event for event in events if event.id in visible]
    nav, sections = [], []
    for group in GROUPS:
        group_events = [event for event in selected if records[event.id]["category"] == group]
        if not group_events:
            continue
        fragment = "winter-" + group
        nav.append(f'<li>{festive.anchor("#" + fragment, t[group])}</li>')
        cards = []
        for event in group_events:
            state = event.edition.state(as_of)
            dates = ""
            if state in ACTIVE:
                part = event.edition.parts[0]
                dates = f'<p>{festive.time(part.start, locale)} – {festive.time(part.end, locale)}</p>'
            url = "#winter-programme" if event.id == landing else event.locales[locale]["route"]
            link = festive.anchor(url, t["detail"] + " · " + event.city)
            cards.append(f'<li><h4>{escape(event.city)}</h4><p>{labels[state]}</p>{dates}<p>{link}</p></li>')
        sections.append(f'<h3 id="{fragment}" tabindex="-1">{t[group]}</h3><ul class="comparison-cards">{"".join(cards)}</ul>')
    overlaps = []
    for start, end, city_a, city_b in overlap(selected, as_of):
        dates = festive.time(start, locale)
        if start != end:
            dates += " – " + festive.time(end, locale)
        overlaps.append(f'<li>{escape(city_a)} · {escape(city_b)} · {dates}</li>')
    matrix = "<ul>" + "".join(overlaps) + "</ul>" if overlaps else f'<p>{t["none"]}</p>'
    return (f'<section><h2 id="winter-comparison" tabindex="-1">{t["compare"]}</h2>'
            f'<nav class="group-links" aria-label="{t["types"]}"><ul>{"".join(nav)}</ul></nav>'
            f'{"".join(sections)}<h3>{t["overlap"]}</h3><p>{t["disclaimer"]}</p>{matrix}</section>')


def detail(event, locale, transport, as_of):
    t = COPY[locale]
    labels = festive.COPY[locale]
    state = event.edition.state(as_of)
    if state in ACTIVE:
        facts = "".join(f'<li>{festive.card(part, locale, part.state(as_of), as_of=as_of)}</li>'
                        for part in event.edition.parts)
        decision = f'<section><h2>{t["choose"]}</h2><p>{escape(event.decision[locale])}</p></section>'
        programme = f'<p>{t["programme-note"]}</p><ul class="comparison-cards">{facts}</ul>'
    else:
        official = festive.source_link(event.edition.parts[0].source) if event.edition.parts else ""
        programme = f'<p>{labels[state]}. {labels["next"]} {official}</p>'
        decision = ""
    access = escape(event.access[locale]) if event.access_source.current(as_of) else t["stale"]
    source = festive.source_link(event.access_source)
    return_link = festive.source_link(transport, t["return"])
    return_status = "" if transport.current(as_of) else t["stale"] + " "
    planner_path = "/fr/outils/itineraire.html" if locale == "fr" else "/tools/itinerary.html"
    planner = festive.anchor(planner_path, t["planner"])
    return (f'<section><h2 id="winter-programme" tabindex="-1">{t["programme"]} · {event.edition.year}</h2>{programme}</section>{decision}'
            f'<section><h2>{t["route"]}</h2><p>{access} {source}</p><p>{t["return-note"]}</p>'
            f'<p>{return_status}{return_link} · {planner}</p></section>')


def select(raw, as_of, *, preview):
    sources, events, records = read(raw)
    current = {event.id for event in events if event.eligible(as_of)
               and sources[records[event.id]["return_source"]].current(as_of)}
    # If Nice cannot host the comparison, keep otherwise eligible detail guides independent.
    visible = {event.id for event in events} if preview else current
    landing = next(event for event in events if event.id == raw["landing"])
    picked, report = [], {}
    for event in events:
        emitted = event.id in visible
        report[event.id] = {"evidence_eligible": event.id in current, "release_approved": False, "emitted": emitted}
        if not emitted:
            continue
        pages = {}
        for locale in festive.LOCALES:
            body = detail(event, locale, sources[records[event.id]["return_source"]], as_of)
            if event.id == landing.id:
                body += compare(events, records, visible, locale, as_of, landing.id)
            elif landing.id in visible:
                url = landing.locales[locale]["route"] + "#winter-comparison"
                body += f'<p>{festive.anchor(url, COPY[locale]["compare"])}</p>'
            pages[locale] = body
        picked.append((festive.family(event.id, event.locales), pages))
    return picked, report


def approved(raw, approval, as_of, *, pages_source=False):
    """Keep approved routes durable but never serve their outdated dated claims."""
    from datetime import timedelta
    from pipeline import parse_date

    sources, events, _ = read(raw)
    pins = {event.id: {locale: page["route"] for locale, page in event.locales.items()}
            for event in events}
    check(approval["version"] == 1 and approval["routes"] == pins,
          "Winter release routes differ from the approved pairs")
    start = parse_date(approval["reviewed_on"])
    end = parse_date(approval["expires_on"])
    check(start <= end and all(source.current(start) and source.current(end) for source in sources.values())
          and all(source.expires_on == end for source in sources.values())
          and all(part.start > end for event in events for part in event.edition.parts),
          "Winter evidence does not fit the shared review window")
    fresh, statuses = select(raw, start, preview=False)
    check(len(fresh) == len(pins) and all(status["evidence_eligible"] for status in statuses.values()),
          "Winter release cannot pin an unverified pair")
    stale, _ = select(raw, end + timedelta(days=1), preview=True)
    lo, hi = start.strftime('%Y%m%d'), end.strftime('%Y%m%d')
    fallback = {family["id"]: pages for family, pages in stale}
    picked = []
    for family, pages in fresh:
        k = family["id"]
        family["winter"] = True
        statuses[k]["release_approved"] = True
        statuses[k]["evidence_eligible"] = start <= as_of <= end
        if pages_source:
            pages = {loc: (f"{{% if winter_day >= {lo} and winter_day <= {hi} %}}"
                           + pages[loc] + "{% else %}" + fallback[k][loc] + "{% endif %}")
                     for loc in festive.LOCALES}
        elif not start <= as_of <= end:
            pages = fallback[k]
        picked.append((family, pages))
    return picked, statuses
