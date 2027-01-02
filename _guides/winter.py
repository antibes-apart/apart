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
        if event.id == "monte-carlo-rally" and state == "stale":
            note = ("Les détails des cérémonies sont à revérifier dans le programme officiel."
                    if locale == "fr" else "Individual ceremony details need rechecking in the official programme.")
            programme = f'<p>{note} {official}</p>'
        else:
            programme = f'<p>{labels[state]}. {labels["next"]} {official}</p>'
        decision = ""
    tickets = [part.booking.source for part in event.edition.parts if part.booking]
    if tickets and event.id == "mandelieu-mimosa-festival":
        title = "Programme et billetterie officielle" if locale == "fr" else "Official programme and ticket information"
        general = ("Les animations de la ville et la réservation d’une place en tribune sont distinctes. "
                   "Vérifiez les conditions de l’activité choisie auprès de l’organisateur." if locale == "fr" else
                   "Town festivities and a reserved grandstand seat are separate choices. Check the organizer’s conditions for the activity you choose.")
        label = "Consulter la billetterie officielle" if locale == "fr" else "Check official ticket information"
        programme_link = festive.source_link(event.edition.parts[0].source, t["programme"])
        programme = (f'<div class="winter-ticket-choice"><h3>{title}</h3><p>{general}</p>'
                     f'<p>{programme_link} · {festive.source_link(tickets[0], label)}</p></div>' + programme)
    access = escape(event.access[locale]) if event.access_source.current(as_of) else t["stale"]
    source = festive.source_link(event.access_source)
    return_link = festive.source_link(transport, t["return"])
    return_status = "" if transport.current(as_of) else t["stale"] + " "
    planner_path = "/fr/outils/itineraire.html" if locale == "fr" else "/tools/itinerary.html"
    planner = festive.anchor(planner_path, t["planner"])
    if event.id == "mandelieu-mimosa-festival":
        week = "/fr/guides/semaine-antibes-littoral-marches-itineraire.html" if locale == "fr" else "/guides/seven-day-antibes-coast-markets-itinerary.html"
        label = "Placer cette sortie dans une semaine souple" if locale == "fr" else "Fit this outing into a flexible week"
        planner += " · " + festive.anchor(week, label)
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


def violet_visit_decision(raw, as_of, pages_source):
    """Render a separate reviewed festival-or-weekday decision for the existing Violet owner."""
    module = raw.get("violet_visit_decision")
    if not module:
        return None
    from travel_guides import read_sources, render_section
    check(set(module) == {"owner", "festival_sources", "museum_sources", "title", "claims"} and
          module["owner"] == "violet-festival-tourrettes" and module["claims"],
          "Violet decision must belong to the existing owner")
    festival, _ = festive.load({"version": 1, "sources": module["festival_sources"], "events": []})
    museum = read_sources(module["museum_sources"])
    check(not (set(festival) & set(museum)), "Duplicate violet decision source")
    sources = {**festival, **museum}
    check(all(set(claim) == {"source", "text", "fallback"} and claim["source"] in sources
              for claim in module["claims"]), "Violet claims require a source and explicit fallback")
    return {lang: render_section(module, sources, lang, as_of, pages_source).replace(
                "<section>", '<section class="violet-visit-decision">', 1).replace("travel_day", "winter_day")
            for lang in festive.LOCALES}


def _base_approved(raw, approval, as_of, *, pages_source=False):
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
        if k == "violet-festival-tourrettes":
            decision = violet_visit_decision(raw, as_of, pages_source)
            if decision:
                pages = {loc: decision[loc] + pages[loc].replace(
                    f'{festive.COPY[loc]["stale"]}. {festive.COPY[loc]["next"]}',
                    ("Le programme détaillé et les conditions d’accès sont à revérifier."
                     if loc == "fr" else "Individual programme and access details need rechecking."), 1)
                         for loc in festive.LOCALES}
        picked.append((family, pages))
    return picked, statuses


def _approved_with_renewals(raw, approval, as_of, *, pages_source=False):
    """Compile bounded per-event evidence renewals without extending other events."""
    from copy import deepcopy
    from datetime import timedelta
    from pipeline import parse_date

    renewals = approval.get("renewals", {})
    if not renewals:
        return _base_approved(raw, approval, as_of, pages_source=pages_source)
    base_start = parse_date(approval["reviewed_on"])
    base_end = parse_date(approval["expires_on"])
    base, _ = _base_approved(raw, approval, base_start, pages_source=True)
    records = {record["id"]: record for record in raw["events"]}

    def owners(record):
        references = {record["access_source"], record["return_source"]}
        for edition in record["editions"]:
            for part in edition["parts"]:
                references.add(part["source"])
                if part.get("booking"):
                    references.add(part["booking"]["source"])
        return references

    ownership = {key: owners(record) for key, record in records.items()}
    revised = {}
    boundaries = {base_start, base_end + timedelta(days=1)}
    for event_id, replacements in renewals.items():
        check(event_id in records and replacements and
              set(replacements) <= ownership[event_id], "Renewal must belong to an approved event")
        for key, source in replacements.items():
            check(key not in revised and
                  not any(key in refs for owner, refs in ownership.items() if owner != event_id),
                  "Renewal must not affect another event")
            first, last = map(parse_date, (source["reviewed_on"], source["expires_on"]))
            check(first >= base_start and first > parse_date(raw["sources"][key]["reviewed_on"])
                  and first <= last and (last-first).days <= 30
                  and all(last < parse_date(part["start"]) for edition in records[event_id]["editions"]
                          for part in edition["parts"]), "Unsafe renewal review window")
            revised[key] = (first, last, source)
            boundaries.update((first, last + timedelta(days=1)))

    def snapshot(day):
        variant = deepcopy(raw)
        for key, (first, _, source) in revised.items():
            if day >= first:
                variant["sources"][key] = source
        sources, events, _ = read(variant)  # all original source/host gates still apply
        # Durable routes are always visible; individual claims depend on their own source window.
        picked, statuses = select(variant, day, preview=True)
        for event in events:
            status = statuses[event.id]
            status["release_approved"] = True
            status["evidence_eligible"] = event.eligible(day) and sources[records[event.id]["return_source"]].current(day)
        return {family["id"]: pages for family, pages in picked}, statuses

    cuts = sorted(boundaries)
    snapshots = [snapshot(day)[0] for day in cuts]
    # Before the original review window, retain the original stale fallback.
    # Preserve the existing pre-review behaviour and date-safe fallback shape.
    old_stale, _ = _base_approved(raw, approval, base_end + timedelta(days=1), pages_source=False)
    fallback_before = {family["id"]: pages for family, pages in old_stale}
    index = max((i for i, date in enumerate(cuts) if date <= as_of), default=-1)
    _, statuses = snapshot(cuts[index] if index >= 0 else base_start - timedelta(days=1))

    old_pages, _ = _base_approved(raw, approval, as_of, pages_source=pages_source)
    unchanged = {family["id"]: pages for family, pages in old_pages}
    picked = []
    for family, old_markup in base:
        key = family["id"]
        # The comparison landing may display a renewed event while its own claims are stale.
        if key not in renewals and key != raw["landing"]:
            picked.append((family, unchanged[key]))
            continue
        pages = {}
        for lang in festive.LOCALES:
            if not pages_source:
                pages[lang] = (snapshots[index] if index >= 0 else fallback_before)[key][lang]
                continue
            sections = []
            for i, day in enumerate(cuts):
                lo = day.strftime("%Y%m%d")
                hi = (cuts[i+1] - timedelta(days=1)).strftime("%Y%m%d") if i+1 < len(cuts) else None
                condition = f"winter_day >= {lo}" + (f" and winter_day <= {hi}" if hi else "")
                tag = "if" if i == 0 else "elsif"
                sections.append(f"{{% {tag} {condition} %}}" + snapshots[i][key][lang])
            pages[lang] = "".join(sections) + "{% else %}" + fallback_before[key][lang] + "{% endif %}"
        picked.append((family, pages))
    return picked, statuses

def approved(raw, approval, as_of, *, pages_source=False):
    """Add date-bounded spectator decisions only to the already approved rally owner."""
    picked, statuses = _approved_with_renewals(raw, approval, as_of, pages_source=pages_source)
    module = approval.get("rally_spectator_decision")
    if not module:
        return picked, statuses
    from travel_guides import read_sources, render_section
    check(set(module) == {"owner", "sources", "title", "claims"} and
          module["owner"] == "monte-carlo-rally" and module["claims"],
          "Rally spectator decision must belong to the existing owner")
    sources = read_sources(module["sources"])
    check(all(set(claim) == {"source", "text", "fallback"} and claim["source"] in sources
              for claim in module["claims"]), "Rally claims require sources and explicit fallback")
    original = next(event for event in raw["events"] if event["id"] == module["owner"])
    event_start = min(festive.parse_date(part["start"]) for edition in original["editions"] for part in edition["parts"])
    check(all(source.expires_on < event_start for source in sources.values()),
          "Rally spectator source review must expire before the event")
    result = []
    for family, pages in picked:
        if family["id"] == module["owner"]:
            pages = {lang: render_section(module, sources, lang, as_of, pages_source).replace(
                "<section>", '<section class="rally-spectator-decision">', 1).replace("travel_day", "winter_day") + page
                     for lang, page in pages.items()}
        result.append((family, pages))
    ticket = approval.get("nice_ticket_decision")
    if ticket:
        check(set(ticket) == {"owner", "sources", "title", "claims"} and
              ticket["owner"] == "nice-carnival" and ticket["claims"], "Invalid Nice ticket decision")
        ticket_sources = read_sources(ticket["sources"])
        check(all(set(claim) == {"source", "text", "fallback"} and claim["source"] in ticket_sources
                  for claim in ticket["claims"]), "Ticket claims require reviewed sources")
        for i, (family, pages) in enumerate(result):
            if family["id"] == ticket["owner"]:
                result[i] = (family, {lang: render_section(ticket, ticket_sources, lang, as_of, pages_source)
                    .replace("<section>", '<section class="nice-ticket-decision">', 1)
                    .replace("travel_day", "winter_day") + page for lang, page in pages.items()})
    # Additional visit decisions belong to existing guide owners, not new routes.
    from travel_guides import read_sources, render_section
    decisions = approval.get("festival_visit_decisions", {})
    allowed = {"nice-carnival", "menton-lemon-festival", "mandelieu-mimosa-festival"}
    check(set(decisions) <= allowed, "Unexpected winter visit decision owner")
    for owner, decision in decisions.items():
        check(set(decision) == {"owner", "sources", "title", "claims"} and decision["owner"] == owner,
              "Invalid winter visit decision")
        sources = read_sources(decision["sources"])
        check(all(set(c) == {"source", "text", "fallback"} and c["source"] in sources
                  for c in decision["claims"]), "Visit decisions need reviewed sources")
        for i, (family, pages) in enumerate(result):
            if family["id"] == owner:
                result[i] = (family, {lang: render_section(decision, sources, lang, as_of, pages_source)
                    .replace("<section>", '<section class="festival-visit-decision">', 1)
                    .replace("travel_day", "winter_day") + page for lang, page in pages.items()})
                break
        else:
            check(False, "Missing approved winter visit owner")
    stay = approval.get("winter_stay_choices")
    if stay:
        check(stay["owner"] == raw["landing"] and [c["days"] for c in stay["choices"]] == [3, 5, 7],
              "Invalid winter stay choices")
        from festive import localized, anchor
        sources = read_sources(stay["sources"])
        check(sources and set(stay["routes"]) <= {f["id"] for f, _ in result},
              "Winter stay links need existing owners")
        routes = {f["id"]: f["locales"] for f, _ in result}
        for i, (family, pages) in enumerate(result):
            if family["id"] != stay["owner"]:
                continue
            new = {}
            for lang in festive.LOCALES:
                title = escape(localized(stay["title"])[lang])
                labels = ("3 days", "5 days", "7 days") if lang == "en" else ("3 jours", "5 jours", "7 jours")
                cards = "".join(f'<li><h3>{label}</h3><p>{escape(localized({k: c[k] for k in festive.LOCALES})[lang])}</p></li>'
                                for label, c in zip(labels, stay["choices"]))
                links = " · ".join(anchor(routes[k][lang]["route"], routes[k][lang]["title"]) for k in stay["routes"])
                planner = "/fr/outils/itineraire.html" if lang == "fr" else "/tools/itinerary.html"
                label = "Composer un itinéraire" if lang == "fr" else "Build your itinerary"
                block = f'<section class="winter-stay-choices"><h2>{title}</h2><ul>{cards}</ul><p>{links}</p><p>{anchor(planner, label)}</p></section>'
                start = max(x.reviewed_on for x in sources.values())
                end = min(x.expires_on for x in sources.values())
                check(start <= end, "Winter stay sources have no shared review window")
                if pages_source:
                    block = f"{{% if winter_day >= {start:%Y%m%d} and winter_day <= {end:%Y%m%d} %}}" + block + "{% endif %}"
                elif not start <= as_of <= end:
                    block = ""
                new[lang] = block + pages[lang]
            result[i] = family, new
            break
    return result, statuses
