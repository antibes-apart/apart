"""Source-reviewed recurring events. Dates are inclusive local civil dates."""
from dataclasses import dataclass
from datetime import date, timedelta
from html import escape
from urllib.parse import urlsplit

from pipeline import check, https, parse_date
from routes import ID, LOCALES

OFFICIAL_HOSTS = {
    "www.antibes-juanlespins.com", "www.antibesjuanlespins.com", "www.nice.fr", "www.explorenicecotedazur.com",
    "www.lignesdazur.com", "autourdemoi.lignesdazur.com", "cannes.com", "www.palaisdesfestivals.com", "www.mairie.mc",
    "www.garesetconnexions.sncf", "www.noel-menton.fr", "www.ville-grasse.fr", "ville.cagnes.fr",
    "www.ter.sncf.com", "www.nicecarnaval.com", "www.fete-du-citron.com", "www.mandelieu-tourisme.com",
    "boutique.mandelieu-tourisme.com", "www.mandelieu.fr", "cotedazurfrance.fr", "vence.fr", "zou.maregionsud.fr",
    "acm.mc", "www.sncf-connect.com",
}
SCOPES = {"market", "programme", "activity"}
STATUSES = {"confirmed", "cancelled", "unannounced"}
TICKETS = {"check-program", "free-entry", "activity-rules", "ticket-required", "free-reservation"}
BOOKING_STATES = {"announced", "information", "sold-out"}
BOOKING_COPY = {
    "en": {"announced": "Opening announced; check the organizer", "information": "Official ticket information",
           "sold-out": "Organizer lists this option as sold out", "stale": "Ticket status needs rechecking"},
    "fr": {"announced": "Ouverture annoncée, à vérifier auprès de l’organisateur",
           "information": "Informations officielles de billetterie",
           "sold-out": "Option annoncée complète par l’organisateur", "stale": "État de la billetterie à revérifier"},
}
COPY = {
    "en": {
        "market": "Market or village", "programme": "Town programme", "activity": "Specific activity",
        "upcoming": "Upcoming", "running": "Within the announced dates", "expired": "Edition ended",
        "stale": "Dates need to be rechecked", "cancelled": "Edition cancelled", "unannounced": "Dates unconfirmed",
        "check-program": "Check individual entry conditions", "free-entry": "Free village entry; activities may differ",
        "activity-rules": "Check activity-specific entry rules",
        "ticket-required": "Ticket required", "free-reservation": "Free with a reservation",
        "routes": "Compare cities and dates", "access": "From the station to the venue", "choose": "What to choose",
        "checked": "Source checked", "official": "Official programme", "more": "Local visit guide",
        "hub": "Compare other Riviera markets", "planner": "Build your itinerary", "rail": "Compare existing TER day trips",
        "operator": "Check TER return service", "two_days": "Two days from Antibes",
        "day1": "Day 1 · Stay local. Pick one Antibes venue and check the date of any activity you want to add.",
        "day2": "Day 2 · Pick one rail outing from the comparison. Choose your return train before leaving and recheck it for holiday changes.",
        "scope": "Each date range belongs to the programme shown. Check individual activity details and holiday changes before travelling.",
        "next": "Use the official programme to check whether a new edition has been announced.",
        "cutoff": "Source review valid through",
    },
    "fr": {
        "market": "Marché ou village", "programme": "Programme de la ville", "activity": "Activité précise",
        "upcoming": "À venir", "running": "Dans la période annoncée", "expired": "Édition terminée",
        "stale": "Dates à revérifier", "cancelled": "Édition annulée", "unannounced": "Dates non confirmées",
        "check-program": "Vérifier les conditions d’entrée", "free-entry": "Village en accès libre, conditions variables pour les activités",
        "activity-rules": "Vérifier les conditions propres à l’activité",
        "ticket-required": "Billet requis", "free-reservation": "Gratuit sur réservation",
        "routes": "Comparer les villes et les dates", "access": "De la gare au lieu de visite", "choose": "Quelle visite choisir",
        "checked": "Source vérifiée le", "official": "Programme officiel", "more": "Guide local de la visite",
        "hub": "Comparer les autres marchés de la Côte d’Azur", "planner": "Composer votre itinéraire", "rail": "Comparer les excursions en TER",
        "operator": "Vérifier le retour en TER", "two_days": "Deux jours depuis Antibes",
        "day1": "Jour 1 · Restez à Antibes. Choisissez un lieu et vérifiez la date de l’activité que vous souhaitez ajouter.",
        "day2": "Jour 2 · Choisissez une excursion en train dans le comparatif. Repérez votre retour avant de partir, puis vérifiez les changements liés aux fêtes.",
        "scope": "Chaque période correspond au programme indiqué. Vérifiez le détail des activités et les changements des jours fériés avant le départ.",
        "next": "Consultez le programme officiel pour savoir si une nouvelle édition a été annoncée.",
        "cutoff": "Validité de la vérification des sources jusqu’au",
    },
}


@dataclass(frozen=True)
class Source:
    url: str
    publisher: str
    reviewed_on: date
    expires_on: date
    renewal: tuple[date, date] | None = None

    def review_window(self, today):
        if self.renewal and today >= self.renewal[0]:
            return self.renewal
        return self.reviewed_on, self.expires_on

    def current(self, today):
        reviewed, expires = self.review_window(today)
        return reviewed <= today <= expires

    def boundaries(self):
        periods = [(self.reviewed_on, self.expires_on)]
        if self.renewal:
            periods.append(self.renewal)
        return {day for start, end in periods for day in (start, end + timedelta(days=1))}


@dataclass(frozen=True)
class Booking:
    state: str
    source: Source
    option: dict | None


@dataclass(frozen=True)
class Part:
    source: Source
    scope: str
    start: date
    end: date
    venue: str
    title: dict
    ticketing: str
    booking: Booking | None = None

    def state(self, as_of):
        if as_of > self.end:
            return "expired"
        if not self.source.current(as_of):
            return "stale"
        return "upcoming" if as_of < self.start else "running"


@dataclass(frozen=True)
class Edition:
    year: int
    status: str
    parts: tuple[Part, ...]

    def state(self, as_of):
        if self.status != "confirmed":
            return self.status
        return self.parts[0].state(as_of)


@dataclass(frozen=True)
class Event:
    id: str
    city: str
    edition: Edition
    access_source: Source
    access: dict
    decision: dict
    locales: dict | None
    fallback: dict | None
    advisories: tuple[tuple[Source, dict], ...] = ()

    def eligible(self, as_of):
        return self.edition.state(as_of) in {"running", "upcoming"} and self.access_source.current(as_of)


def localized(value):
    check(set(value) == set(LOCALES) and all(isinstance(s, str) and s.strip() for s in value.values()),
          "Event copy needs both languages")
    return value


def load(raw):
    check(raw["version"] == 1, "Unknown event manifest version")
    sources = {}
    for key, record in raw["sources"].items():
        url = record["url"]
        check(ID.fullmatch(key) and https(url) and urlsplit(url).netloc in OFFICIAL_HOSTS,
              f"Unofficial event source: {key}")
        reviewed, expires = (parse_date(record[key]) for key in ("reviewed_on", "expires_on"))
        check(reviewed <= expires and (expires - reviewed).days <= 30 and record["publisher"].strip(),
              f"Invalid event source review window: {key}")
        renewal = None
        if "renewal" in record:
            fresh = record["renewal"]
            check(set(fresh) == {"reviewed_on", "expires_on"}, f"Invalid renewal fields: {key}")
            begin, end = (parse_date(fresh[field]) for field in ("reviewed_on", "expires_on"))
            check(expires < begin <= end and (end - begin).days <= 30, f"Invalid source renewal: {key}")
            renewal = (begin, end)
        sources[key] = Source(url, record["publisher"], reviewed, expires, renewal)
    events = []
    seen = set()
    for record in raw["events"]:
        key = record["id"]
        check(ID.fullmatch(key) and key not in seen and record["city"].strip(), "Invalid or repeated event identity")
        seen.add(key)
        editions = {}
        for edition in record["editions"]:
            year, status = edition["year"], edition["status"]
            check(type(year) is int and 2000 <= year <= 2098 and year not in editions and status in STATUSES,
                  f"Invalid event edition: {key}")
            parts = []
            for raw_part in edition["parts"]:
                start, end = (parse_date(raw_part[key]) for key in ("start", "end"))
                check(start.year == year and start <= end and end.year <= year + 1
                      and raw_part["scope"] in SCOPES and raw_part["ticketing"] in TICKETS
                      and raw_part["venue"].strip(), f"Unverified event claim: {key}")
                ticket = raw_part.get("booking")
                booking = None
                if ticket is not None:
                    check(set(ticket) <= {"state", "source", "option"} and ticket["state"] in BOOKING_STATES,
                          f"Invalid booking evidence: {key}")
                    option = localized(ticket["option"]) if "option" in ticket else None
                    booking = Booking(ticket["state"], sources[ticket["source"]], option)
                parts.append(Part(sources[raw_part["source"]], raw_part["scope"], start, end, raw_part["venue"],
                                  localized(raw_part["title"]), raw_part["ticketing"], booking))
            check((status != "confirmed" or parts) and (not parts or parts[0].scope != "activity"),
                  f"Missing primary programme: {key}")
            check(status != "unannounced" or not parts, f"Unannounced edition has dates: {key}")
            editions[year] = Edition(year, status, tuple(parts))
        check(editions, f"Missing edition: {key}")
        notes = []
        for advisory in record.get("advisories", []):
            check(set(advisory) == {"source", "text"}, f"Invalid independent event advisory: {key}")
            notes.append((sources[advisory["source"]], localized(advisory["text"])))
        events.append(Event(key, record["city"], editions[max(editions)], sources[record["access_source"]],
                            localized(record["access"]), localized(record["decision"]), record["locales"],
                            localized(record["fallback"]) if "fallback" in record else None, tuple(notes)))
    return sources, events


def family(key, locales):
    return {"id": key, "intent": key, "template": "festive", "parent": "/about.html", "locales": locales,
            "approval": {"content_reviewed": False, "index_release": False}}


def families(raw):
    _, events = load(raw)
    return [family("riviera-christmas-markets", raw["hub"]),
            *(family(event.id, event.locales) for event in events if event.locales)]


def anchor(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def source_link(source, label=None):
    return anchor(source.url, label or source.publisher)


def time(day, locale):
    # ISO display preserves the edition year across December/January.
    value = day.isoformat()
    display = f"{day.day:02d}/{day.month:02d}/{day.year}" if locale == "fr" else value
    return f'<time datetime="{value}">{display}</time>'


def card(part, locale, state, *, summarize=False, approved=False, as_of=None):
    t = COPY[locale]
    heading = t[part.scope] + " · " + part.title[locale]
    reviewed, expires = part.source.review_window(as_of) if as_of else (part.source.reviewed_on, part.source.expires_on)
    dates = ""
    if state in {"upcoming", "running"}:
        dates = (f'<p>{time(part.start, locale)} – {time(part.end, locale)} · {escape(part.venue)}</p>'
                 f'<p>{t[part.ticketing]}</p>')
        if part.booking:
            booking = part.booking
            status = booking.state if as_of and booking.source.current(as_of) else "stale"
            label = BOOKING_COPY[locale][status]
            if booking.option:
                label = booking.option[locale] + " · " + label
            dates += f'<p>{source_link(booking.source, label)} · {t["checked"]} {time(booking.source.reviewed_on, locale)}</p>'
    if dates and approved:
        dates += f'<p>{t["cutoff"]} {time(expires, locale)}.</p>'
    tag = "h3" if not summarize else "p"
    return (f'<{tag}>{escape(heading)}</{tag}><p>{t[state]}</p>{dates}'
            f'<p>{source_link(part.source)} · {t["checked"]} {time(reviewed, locale)}</p>')


def locale_content(key, locale, raw, sources, events, visible, as_of, *, approved=False):
    t = COPY[locale]
    rail = source_link(sources[raw["rail_source"]], t["operator"])
    planner_path = "/fr/outils/itineraire.html" if locale == "fr" else "/tools/itinerary.html"
    planner = anchor(planner_path, t["planner"])
    rail_guide = ("/fr/guides/cote-azur-sans-voiture-ter.html" if locale == "fr"
                  else "/guides/french-riviera-without-car-ter.html")
    links = f'<p>{rail} · {planner} · {anchor(rail_guide, t["rail"])}</p>'
    if key == "riviera-christmas-markets":
        cards = []
        for event in events:
            edition = event.edition
            state = edition.state(as_of)
            primary = card(edition.parts[0], locale, state, summarize=True, approved=approved, as_of=as_of) if edition.parts else t[state]
            detail = ""
            if event.locales and event.id in visible:
                detail = "<p>" + anchor(event.locales[locale]["route"], t["more"] + " · " + event.city) + "</p>"
            cards.append(f'<li><h3>{escape(event.city)}</h3>{primary}{detail}</li>')
        return (f'<section><h2>{t["routes"]}</h2><p>{t["scope"]}</p>'
                f'<ul class="comparison-cards">{"".join(cards)}</ul></section>'
                f'<section><h2>{t["two_days"]}</h2><ol><li>{t["day1"]}</li><li>{t["day2"]}</li></ol>{links}</section>')
    event = next(item for item in events if item.id == key)
    edition = event.edition
    state = edition.state(as_of)
    if state in {"running", "upcoming"}:
        parts = "".join(f'<li>{card(part, locale, part.state(as_of), approved=approved, as_of=as_of)}</li>' for part in edition.parts)
        schedule = f'<ul class="comparison-cards">{parts}</ul>'
        decision = f'<section><h2>{t["choose"]}</h2><p>{escape(event.decision[locale])}</p></section>'
    else:
        authority = source_link(edition.parts[0].source, t["official"]) if edition.parts else ""
        schedule = f'<p>{t[state]}. {t["next"]} {authority}</p>'
        decision = (f'<section><h2>{t["choose"]}</h2><p>{escape(event.fallback[locale])}</p></section>'
                    if approved and event.fallback else "")
    notes = "".join(
        f'<p>{escape(copy[locale])} {source_link(source)} · {t["checked"]} {time(source.review_window(as_of)[0], locale)}.</p>'
        for source, copy in event.advisories if source.current(as_of)
    )
    advisory = f'<section><h2>{"Practical alerts" if locale == "en" else "Informations pratiques"}</h2>{notes}</section>' if notes else ""
    access = escape(event.access[locale]) if event.access_source.current(as_of) else t["stale"]
    hub = anchor(raw["hub"][locale]["route"], t["hub"]) if "riviera-christmas-markets" in visible else ""
    return (f'<section><h2>{t["official"]} · {edition.year}</h2><p>{t["scope"]}</p>{schedule}</section>'
            f'{decision}{advisory}<section><h2>{t["access"]}</h2><p>{access} {source_link(event.access_source)}</p>'
            f'{links}<p>{hub}</p></section>')


def select(raw, families, as_of, *, preview):
    sources, events = load(raw)
    hub = "riviera-christmas-markets"
    current = {event.id for event in events if event.locales and event.eligible(as_of)}
    hub_ready = len(current) >= 2 and sources[raw["rail_source"]].current(as_of)
    visible = {hub, *(event.id for event in events if event.locales)} if preview else current | ({hub} if hub_ready else set())
    # A release candidate without the comparison route would orphan detail links.
    if not preview and not hub_ready:
        visible = set()
    picked, report = [], {}
    for family in families:
        key = family["id"]
        eligible = hub_ready if key == hub else key in current and hub_ready
        emitted = key in visible
        report[key] = {"evidence_eligible": eligible, "release_approved": False, "emitted": emitted}
        if emitted:
            copy = {locale: locale_content(key, locale, raw, sources, events, visible, as_of) for locale in LOCALES}
            picked.append((family, copy))
    return picked, report


def approved_families(raw, approval):
    approved = families(raw)
    routes = {family["id"]: {locale: page["route"] for locale, page in family["locales"].items()}
              for family in approved}
    check(approval["version"] == 1 and len(routes) == 5 and routes == approval["routes"],
          "Festive routes do not match the scoped production allowlist")
    return approved


def pages_timeline(render, sources, parts):
    # Each state changes only at one of these boundaries, inclusive Paris civil days.
    days = {date(1900, 1, 1)}
    for source in sources:
        days.update(source.boundaries())
    for part in parts:
        days.update((part.start, part.end + timedelta(days=1)))
    states = []
    for day in sorted(days):
        html = render(day)
        if not states or html != states[-1][1]:
            states.append((day, html))
    if len(states) == 1:
        return states[0][1]
    blocks = []
    for index, ((_, html), (next_day, _)) in enumerate(zip(states, states[1:])):
        token = "if" if index == 0 else "elsif"
        blocks.append(f"{{% {token} festive_day < {next_day:%Y%m%d} %}}{html}")
    return "".join(blocks) + "{% else %}" + states[-1][1] + "{% endif %}"


def approved_content(raw, families, as_of, *, pages_source):
    sources, events = load(raw)
    visible = {family["id"] for family in families}
    selected, report = [], {}
    for family in families:
        key = family["id"]
        relevant = [event for event in events if event.id == key] if key != "riviera-christmas-markets" else events
        relevant_sources = [event.access_source for event in relevant]
        parts = [part for event in relevant for part in event.edition.parts]
        relevant_sources.extend(part.source for part in parts)
        if key != "riviera-christmas-markets":
            relevant_sources.extend(source for event in relevant for source, _ in event.advisories)
        pages = {}
        for locale in LOCALES:
            def render(day):
                return locale_content(key, locale, raw, sources, events, visible, day, approved=True)
            pages[locale] = pages_timeline(render, relevant_sources, parts) if pages_source else render(as_of)
        selected.append((family, pages))
        report[key] = {"release_approved": True, "emitted": True}
    return selected, report
