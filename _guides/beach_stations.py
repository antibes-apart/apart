"""Render a station-to-beach decision using the existing eligible comparator rows."""
from html import escape
from urllib.parse import urlsplit

from pipeline import check, entity_id, https, parse_date
from routes import ID, LOCALES, bilingual

ANCHOR = "#beach-stations"
FACILITIES = ("toilet_type", "shower_count")
COPY = {
    "en": {
        "choose": "Choose the beach first, then check that your train stops at the station you need.",
        "luggage": "With bags or a pushchair, check the station exit and beach entrance separately. Confirm any step-free route and facilities you need before setting off.",
        "station": "Official station information", "train": "Check train stops with SNCF Connect",
        "map": "Official town map", "tourism": "Tourist Office beach guide",
        "planner": "Build an itinerary", "comparison": "Compare all documented beach facilities",
        "fallback": "The station-to-beach details need review. Check your destination on the official map and confirm your station with SNCF Connect.",
        "checked": "Station and beach references checked",
        "scope": "Facilities are from the dated municipal survey. A blank entry means the survey did not report it."
    },
    "fr": {
        "choose": "Choisissez d’abord la plage, puis vérifiez que votre train dessert la gare voulue.",
        "luggage": "Avec des bagages ou une poussette, vérifiez séparément la sortie de gare et l’entrée de la plage. Confirmez le parcours sans marches et les équipements dont vous avez besoin avant de partir.",
        "station": "Informations officielles sur la gare", "train": "Vérifier les arrêts sur SNCF Connect",
        "map": "Plan officiel de la ville", "tourism": "Guide des plages de l’office de tourisme",
        "planner": "Composer un itinéraire", "comparison": "Comparer tous les équipements recensés",
        "fallback": "Les indications entre gare et plage doivent être revérifiées. Repérez votre destination sur le plan officiel et confirmez votre gare sur SNCF Connect.",
        "checked": "Sources sur les gares et les plages vérifiées le",
        "scope": "Les équipements proviennent du relevé municipal daté. Une case vide indique une information non renseignée."
    },
}


def validate(config):
    check(config["version"] == 1 and type(config["index_release"]) is bool and all(ID.fullmatch(config[key]) for key in ("target", "comparison"))
          and config["target"] != config["comparison"], "Invalid beach station comparison")
    parse_date(config["reviewed_on"])
    official(config["operator"], "www.sncf-connect.com")
    check(set(config["locales"]) == set(LOCALES), "Beach station comparison needs both languages")
    for locale, entry in config["locales"].items():
        check(set(entry) == {"heading", "map", "tourism", "planner"} and entry["heading"].strip(),
              "Incomplete beach station links")
        for key in ("map", "tourism"):
            official(entry[key], "www.antibesjuanlespins.com")
        check(entry["planner"].startswith("/fr/outils/" if locale == "fr" else "/tools/")
              and urlsplit(entry["planner"]).path == entry["planner"] and ".." not in entry["planner"],
              "Invalid localized itinerary path")
    stations = config["stations"]
    check(len(stations) >= 2 and len({station["sector"] for station in stations}) == len(stations),
          "Station comparison requires different sectors")
    seen = set()
    for station in stations:
        official(station["source"], "www.ter.sncf.com")
        bilingual({locale: {"note": station[locale]} for locale in LOCALES}, {"note"})
        check(bool(station["beaches"]), "Each station needs named beaches")
        for beach in station["beaches"]:
            key = entity_id(beach["id"])
            check(key.startswith("place:antibes-beaches:") and key not in seen, "Duplicate or invalid beach mapping")
            seen.add(key)
            official(beach["source"], "www.antibes-juanlespins.com")
            bilingual({locale: {"note": beach[locale]} for locale in LOCALES}, {"note"})


def official(url, host):
    check(https(url) and urlsplit(url).netloc == host, "Unverified beach station source host")


def groups_for(config, as_of, comparison):
    age = (parse_date(as_of) - parse_date(config["reviewed_on"])).days
    if not 0 <= age <= 120:
        return []
    matched = []
    for station in config["stations"]:
        available = dict(comparison.get(station["sector"], ()))
        beaches = [(beach, available[beach["id"]]) for beach in station["beaches"] if beach["id"] in available]
        if not beaches:
            return []
        matched.append((station, beaches))
    return matched


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def render(config, matched, locale, comparator, render_record):
    t = COPY[locale]
    page = config["locales"][locale]
    related = [(config["operator"], t["train"]), (page["map"], t["map"]),
               (page["tourism"], t["tourism"]), (page["planner"], t["planner"])]
    if comparator:
        related.append((comparator, t["comparison"]))
    references = "<ul>" + "".join(f"<li>{link(url, name)}</li>" for url, name in related) + "</ul>"
    heading = f'<h2 id="{ANCHOR[1:]}" tabindex="-1">{escape(page["heading"])}</h2>'
    if not matched:
        return f'<section aria-labelledby="{ANCHOR[1:]}">{heading}<p>{t["fallback"]}</p>{references}</section>'
    stations = []
    credits = set()
    for station, beaches in matched:
        cards = []
        for beach, fields in beaches:
            cards.append(render_record(fields, locale, FACILITIES, shared_source=True, note=beach, level=4))
            for fact in fields.values():
                for source in fact["provenance"]:
                    if source["source"] == "antibes-beaches":
                        credits.add((source["url"], source["attribution"]))
        stations.append(f'<h3>{escape(station["name"])}</h3><p>{escape(station[locale])} '
                        f'{link(station["source"], t["station"] + " · " + station["name"])}</p>'
                        f'<ul class="comparison-cards">{"".join(cards)}</ul>')
    date = config["reviewed_on"]
    credit = " · ".join(link(url, attribution) for url, attribution in sorted(credits))
    licence = link("https://www.etalab.gouv.fr/licence-ouverte-open-licence", "Licence Ouverte / Open Licence 2.0")
    return (f'<section aria-labelledby="{ANCHOR[1:]}">{heading}<p>{t["choose"]} {t["luggage"]}</p>'
            f'{"".join(stations)}<p>{t["checked"]} <time datetime="{date}">{date}</time>.</p>'
            f'<p>{t["scope"]} {credit} · {licence}</p>{references}</section>')
