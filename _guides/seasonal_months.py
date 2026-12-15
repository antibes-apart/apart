"""Monthly visit decisions joined to complete historical station aggregates."""
from urllib.parse import urlsplit

from cannes_events import link
from pipeline import check


DATASET = "https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-mensuelles/"
STATION = "06088001"
PERIOD = "1991–2020"


def select(raw):
    check(raw["version"] == 1 and raw["station"] == STATION
          and raw["period"] == [1991, 2020] and raw["license"] == "lov2"
          and raw["complete_years"] == 30, "Unverified climate provenance")
    selected, report, seen = [], {}, set()
    for month in raw["months"]:
        n = month["month"]
        check(type(n) is int and 1 <= n <= 12 and n not in seen, "Invalid seasonal month")
        seen.add(n)
        source = urlsplit(month["source"])
        check(source.scheme == "https" and source.netloc == "www.antibes-juanlespins.com", "Unofficial activity source")
        check(type(month["temp"]) in (int, float) and -20 < month["temp"] < 45
              and type(month["rain"]) in (int, float) and 0 <= month["rain"] < 600, "Invalid climate values")
        check(set(month["locales"]) == {"en", "fr"}, "Month requires both languages")
        ident = f"antibes-month-{n}"
        by_locale = {}
        for lang in ("en", "fr"):
            fr = lang == "fr"
            fmt = lambda value: str(value).replace(".", ",") if fr else str(value)
            title = "Repères climatiques, pas une prévision" if fr else "Historical climate, not a forecast"
            station = ("Nice-Aéroport, repère régional et non mesure à Antibes"
                       if fr else "Nice Airport, a regional proxy, not an Antibes measurement")
            temp = "Température moyenne mensuelle" if fr else "Mean monthly air temperature"
            rain = "Cumul mensuel moyen des précipitations" if fr else "Average monthly total precipitation"
            more = "Information officielle et conditions à jour" if fr else "Official local information and current conditions"
            by_locale[lang] = (
                f'<section><h2>{title}</h2><p>{station} ({STATION}), {PERIOD}.</p>'
                f'<ul><li>{temp}: {fmt(month["temp"])} °C</li>'
                f'<li>{rain}: {fmt(month["rain"])} mm</li></ul>'
                f'<p>{link(DATASET, "Météo-France · Licence Ouverte 2.0")}</p></section>'
                f'<p>{link(month["source"], more)}</p>'
            )
        family = {"id": ident, "intent": f"{ident}-seasonal-visit", "template": "festive",
                  "parent": "/about.html", "locales": month["locales"],
                  "approval": {"content_reviewed": False, "index_release": False}}
        selected.append((family, by_locale))
        report[ident] = {"climate_station": STATION, "period": raw["period"], "release_approved": False}
    return selected, report
