"""Dated editorial route cards. Operator links are evidence, not a timetable feed."""
from dataclasses import dataclass
from html import escape
import re
from urllib.parse import urlsplit

from pipeline import check, entity_id, https, parse_date

LOCALES = ("en", "fr")
MODES = {"rail-arrival": "station", "walk": "tourism", "ter": "rail", "tram": "operator", "transfer": "operator"}
SOURCE_ROLES = {
    "rail": {"www.sncf-connect.com"},
    "station": {"www.ter.sncf.com", "www.garesetconnexions.sncf"},
    "operator": {"www.nice.aeroport.fr"},
    "tourism": {"www.antibesjuanlespins.com", "www.palaisdesfestivals.com",
                "www.explorenicecotedazur.com", "www.menton-riviera-merveilles.fr"},
}
TIMING = re.compile(
    r"\b\d{1,2}[:h]\d{2}\b|\b\d+(?:[.,]\d+)?\s*(?:minutes?|hours?|heures?|km|euros?)\b|[€$]"
    r"|\b(?:every|toutes? les)\s+\d+", re.I)
ID = re.compile(r"[a-z]+(?:-[a-z0-9]+)*")
COPY = {
    "en": {"stops": "Compare the options", "steps": "Follow the transfer", "on_arrival": "What to do",
           "planning": "What to check", "checked": "Sources checked", "walk": "On foot",
           "rail-arrival": "Train arrival", "ter": "TER", "tram": "Tram connection",
           "transfer": "Station transfer"},
    "fr": {"stops": "Comparer les options", "steps": "Suivre la correspondance",
           "on_arrival": "Que faire", "planning": "À vérifier", "checked": "Sources vérifiées le",
           "walk": "À pied", "rail-arrival": "Arrivée en train", "ter": "TER",
           "tram": "Liaison en tramway", "transfer": "Correspondance vers la gare"},
}


@dataclass(frozen=True)
class Evidence:
    role: str
    url: str
    reviewed_on: str
    label: dict


@dataclass(frozen=True)
class Route:
    id: str
    mode: str
    origin: str
    destination: str
    sources: tuple[Evidence, ...]
    entities: tuple[str, ...]
    locales: dict


def bilingual(copy, fields):
    check(set(copy) == set(LOCALES), "Route evidence needs both languages")
    for locale, row in copy.items():
        check(set(row) == fields, f"Unexpected {locale} route copy fields")
        for value in row.values():
            check(isinstance(value, str) and value.strip() and not TIMING.search(value),
                  f"{locale}: invalid or time-sensitive route copy")
    check(copy["en"] != copy["fr"], "Route evidence is untranslated")


def read_sources(raw_sources):
    sources = {}
    for key, raw in raw_sources.items():
        check(ID.fullmatch(key) and set(raw) == {"role", "url", "reviewed_on", "label"},
              f"Invalid route evidence {key}")
        role = raw["role"]
        check(role in SOURCE_ROLES and https(raw["url"])
              and urlsplit(raw["url"]).netloc in SOURCE_ROLES[role], f"{key}: unexpected evidence host")
        parse_date(raw["reviewed_on"])
        labels = raw["label"]
        check(set(labels) == set(LOCALES)
              and all(isinstance(value, str) and value.strip() for value in labels.values()),
              f"{key}: missing evidence label")
        sources[key] = Evidence(**raw)
    return sources


def read_routes(family, sources):
    records = []
    seen = set()
    for raw in family["records"]:
        check(set(raw) == {"id", "mode", "origin", "destination", "sources", "entities", "locales"},
              "Unexpected route fields; schedules and numeric durations are outside this schema")
        key, mode = raw["id"], raw["mode"]
        check(ID.fullmatch(key) and key not in seen and mode in MODES, f"Invalid route ID or mode {key}")
        seen.add(key)
        for label in ("origin", "destination"):
            check(isinstance(raw[label], str) and raw[label].strip() and not TIMING.search(raw[label]),
                  f"{key}: missing or invalid route endpoint")
        ids = raw["sources"]
        check(ids and len(set(ids)) == len(ids) and all(item in sources for item in ids),
              f"{key}: missing or invalid route evidence")
        evidence = tuple(sources[item] for item in ids)
        check(any(source.role == MODES[mode] for source in evidence),
              f"{key}: missing primary evidence for {mode}")
        bilingual(raw["locales"], {"title", "on_arrival", "planning"})
        records.append(Route(key, mode, raw["origin"], raw["destination"], evidence,
                             tuple(entity_id(item) for item in raw["entities"]), raw["locales"]))
    check(len(records) >= 3, "A route family needs at least three documented records")
    if family["layout"] == "steps":
        check(all(first.destination == second.origin for first, second in zip(records, records[1:])),
              "The transfer steps do not connect")
    if all(record.mode == "ter" for record in records):
        check(len({item.origin for item in records}) == 1
              and len({item.destination for item in records}) == len(records),
              "Day trips must share an origin and have distinct destinations")
    return records


def route_evidence_blockers(records, data):
    check(data["view"] == "eligible", "Routes require the eligible place projection")
    as_of = parse_date(data["as_of"])
    blockers = []
    for record in records:
        for source in record.sources:
            age = (as_of - parse_date(source.reviewed_on)).days
            if not 0 <= age <= 120:
                blockers.append(f"{record.id}: dated route evidence needs review")
                break
        if any(entity not in data["entities"] for entity in record.entities):
            blockers.append(f"{record.id}: required eligible place is unavailable")
    return blockers


def render_route_card(record, locale):
    labels = COPY[locale]
    copy = {key: escape(value) for key, value in record.locales[locale].items()}
    links = " · ".join(f'<a href="{escape(source.url)}">{escape(source.label[locale])}</a>'
                       for source in record.sources)
    checked = ", ".join(sorted({source.reviewed_on for source in record.sources}))
    return f'''<li>
<h3>{copy["title"]}</h3>
<p>{labels[record.mode]} · {escape(record.origin)} → {escape(record.destination)}</p>
<p><strong>{labels["on_arrival"]}</strong> · {copy["on_arrival"]}</p>
<p><strong>{labels["planning"]}</strong> · {copy["planning"]}</p>
<p>{labels["checked"]} {checked} · {links}</p>
</li>'''


def render_routes(records, locale, layout):
    labels = COPY[locale]
    cards = "".join(render_route_card(record, locale) for record in records)
    heading = labels["steps" if layout == "steps" else "stops"]
    tag = 'ol' if layout == "steps" else 'ul'
    opening = ' class="comparison-cards"' if layout == "options" else ''
    return f'<section><h2>{heading}</h2><{tag}{opening}>{cards}</{tag}></section>'
