"""Render reviewed Antibes travel claims in previews and GitHub Pages."""
from dataclasses import replace
from html import escape
from urllib.parse import urlsplit

from cannes_events import date_label, link
from festive import Source, localized
from pipeline import check, https, parse_date
from routes import LOCALES
from stay_comparisons import comparison_section, validate_comparison
from traveler_profiles import profile_section

OFFICIAL_HOSTS = {
    "traindesmerveilles.info", "museedesmerveilles.departement06.fr",  # Verified venue operator and department museum.
    "www.nicecarnaval.com", "www.mandelieu-tourisme.com", "www.education.gouv.fr", "midem.com", "cotedazurfrance.fr",
    "www.saint-tropez.fr",
    "www.lamediterraneeavelo.com",
    "www.cpzou.fr",
    "www.parc-phoenix.org",
    "museephotographie.nice.fr",
    "www.comune.ventimiglia.im.it", "ventimiglia.it",
    "www.menton.fr", "cannes.com",
    "www.trans-cote-azur.com", "www.riviera-lines.com", "www.anthea-antibes.fr",
    "www.antibes-juanlespins.com", "billetterie-picasso.antibes-juanlespins.com",
    "www.sncf-connect.com", "www.paysdegrassetourisme.fr",
    "www.envibus.fr", "www.biot-tourisme.com", "zou.maregionsud.fr", "www.saint-pauldevence.com",
    "www.agglo-sophiaantipolis.fr",
    "www.cannes.com", "www.cannes-ilesdelerins.com", "www.explorenicecotedazur.com",
    "autourdemoi.lignesdazur.com", "www.nice.fr", "www.fete-du-citron.com",
    "www.antibesjuanlespins.com", "www.nice.aeroport.fr", "www.garesetconnexions.sncf",
    "www.menton-riviera-merveilles.fr", "www.visitmonaco.com", "monservicepublic.gouv.mc",
    "www.antipolis-events.com",
    "www.monacoyachtshow.com", "acm.mc",
    "www.vallauris-golfe-juan.fr", "musees-nationaux-alpesmaritimes.fr", "vence.fr",
    "www.villefranche-sur-mer.fr", "www.saintjeancapferrat-tourisme.fr",
    "famm.com", "centrephotographiemougins.com", "mougins.fr", "mouginstourisme.com",
    "palmdeplacements.fr", "musees.cagnes.fr", "tourisme.cagnes.fr", "www.lignesdazur.com",
    "www.mnhn.fr", "www.menton-riviera-merveilles.fr", "boutique.menton-riviera-merveilles.fr", "www.ter.sncf.com",
    "www.musee-matisse-nice.org", "www.villakerylos.fr", "www.villa-ephrussi.com", "villa-ephrussi.com",
    "musee.oceano.org", "www.palais.mc", "www.cam.mc", "www.roquebrune-cap-martin.fr",
    "capmoderne.monuments-nationaux.fr", "www.frejus.fr", "www.cloitre-frejus.fr", "sillages.paysdegrasse.fr", "musees.paysdegrasse.fr", "usines-parfum.fragonard.com", "www.vallaurisgolfejuan-tourisme.fr", "www.verreriebiot.com", "deliberations.antibes-juanlespins.com", "jardin-thuret.hub.inrae.fr",
}
COHORTS = {
    "AH": {"antibes-map-orientation"},
    "AG": {"riviera-snow-bus-choice"},
    "AF": {"riviera-boat-trip-choice"},
    "AE": {"riviera-coastal-walk-choice"},
    "AD": {"riviera-garden-day-trips"},
    "AC": {"riviera-public-beaches-by-train"},
    "AB": {"saint-tropez-without-car"},
    "AA": {"riviera-coastal-cycle-rail"},
    "Z": {"riviera-luggage-storage"},
    "Y": {"riviera-inland-rail-choice"},
    "X": {"riviera-family-nature-science"},
    "W": {"nice-old-town-castle-hill"},
    "V": {"ventimiglia-day-trip"},
    "U": {"riviera-market-choice"},
    "T": {"riviera-hilltop-villages"},
    "S": {"riviera-transport-pass"},
    "M": {"antibes-month-1", "antibes-month-2", "antibes-month-4", "antibes-month-9", "antibes-month-11"},
    "N": {"grasse", "biot", "saint-paul-de-vence", "lerins", "eze"},
    "O": {"picasso-museum-antibes", "fort-carre-antibes", "cap-antibes-coastal-path",
          "antibes-provencal-market", "antibes-rainy-day"},
    "P": {"antibes-vs-nice", "antibes-vs-cannes", "antibes-vs-juan-les-pins",
          "antibes-vs-menton", "antibes-vs-monaco"},
    "Q": {"antibes-with-toddlers", "free-things-to-do-antibes"},
    "R": {"monaco-yacht-show", "monaco-e-prix", "vallauris", "vence", "villefranche-sur-mer",
          "maurice-rouvier-promenade", "mougins-museums", "haut-de-cagnes-grimaldi", "menton-garavan-gardens",
          "nice-cimiez-museums", "beaulieu-cap-ferrat-villas",
          "monaco-rocher-visits", "roquebrune-castle-cap-moderne",
          "cannes-suquet-vieux-port", "frejus-roman-cloister"},
}
ORDERS = "https://deliberations.antibes-juanlespins.com/jsp/summary_orders.jsp?role=usager"
DATASET = "https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-mensuelles/"
RELATED = {
    "airport": {"en": ("/guides/nice-airport-to-antibes-by-train.html", "Plan the airport-to-Antibes rail transfer"),
                "fr": ("/fr/guides/aeroport-nice-antibes-en-train.html", "Prévoir le trajet de l’aéroport à Antibes en train")},
    "week": {"en": ("/guides/seven-day-antibes-coast-markets-itinerary.html", "Plan a flexible week on the French Riviera"),
             "fr": ("/fr/guides/semaine-antibes-littoral-marches-itineraire.html", "Prévoir une semaine souple sur la Côte d’Azur")},
    "transport": {"en": ("/guides/antibes-car-or-public-transport.html", "Compare car and public transport choices"),
                  "fr": ("/fr/guides/antibes-voiture-ou-transports.html", "Comparer la voiture et les transports en commun")},
    "budget": {"en": ("/tools/holiday-budget.html", "Plan your holiday budget"),
               "fr": ("/fr/outils/budget-vacances.html", "Prévoir le budget du séjour")},
    "rail": {"en": ("/guides/french-riviera-without-car-ter.html", "Compare Riviera trips by train"),
             "fr": ("/fr/guides/cote-azur-sans-voiture-ter.html", "Comparer les excursions en TER")},
    "itinerary": {"en": ("/tools/itinerary.html", "Build an itinerary"),
                  "fr": ("/fr/outils/itineraire.html", "Composer un itinéraire")},
    "local": {"en": ("/guides/antibes-without-car.html", "Antibes without a car"),
              "fr": ("/fr/guides/antibes-sans-voiture.html", "Antibes sans voiture")},
    "beaches": {"en": ("/guides/antibes-public-beach-facilities.html", "Compare Antibes beach facilities"),
                "fr": ("/fr/guides/plages-publiques-antibes-equipements.html", "Comparer les équipements des plages")},
}


def read_sources(records):
    sources = {}
    for key, record in records.items():
        url = record["url"]
        check(https(url) and urlsplit(url).netloc in OFFICIAL_HOSTS and record["publisher"].strip(),
              f"Unofficial travel source: {key}")
        reviewed = parse_date(record["reviewed_on"])
        expires = parse_date(record["expires_on"])
        check(0 <= (expires - reviewed).days <= 30, f"Invalid travel review window: {key}")
        sources[key] = Source(url, record["publisher"], reviewed, expires)
    return sources


def validate_climate(climate):
    check(climate["station"] == "06088001" and climate["period"] == [1991, 2020] and climate["license"] == "lov2"
          and climate["complete_years"] == 30 and climate["url"] == DATASET
          and set(climate["monthly"]) == {"1", "2", "4", "9", "11"}, "Unverified climate provenance")
    for month, entry in climate["monthly"].items():
        check(entry.get("rain_station") == ("06004002" if month == "11" else None),
              "Unverified rainfall station")
        check(type(entry["temp"]) in (float, int) and -20 < entry["temp"] < 45
              and type(entry["rain"]) in (float, int) and 0 <= entry["rain"] < 600, "Invalid climate values")


def climate_section(climate, month, lang):
    entry = climate["monthly"][str(month)]
    temp, rain = str(entry["temp"]), str(entry["rain"])
    if lang == "fr":
        temp, rain = temp.replace(".", ","), rain.replace(".", ",")
        heading = "Repères climatiques historiques"
        explanation = "Nice-Aéroport (06088001), repère régional pour 1991–2020. Ces moyennes ne prévoient pas la météo à Antibes."
        temperature, precipitation = "Température moyenne de l’air", "Cumul mensuel moyen des précipitations"
        license_label = "Météo-France · Licence Ouverte 2.0"
    else:
        heading = "Historical climate"
        explanation = "Nice Airport (06088001), a regional reference for 1991–2020. These averages cannot forecast the weather in Antibes."
        temperature, precipitation = "Mean air temperature", "Average monthly precipitation total"
        license_label = "Météo-France · Open Licence 2.0"
    if entry.get("rain_station"):
        if lang == "fr":
            explanation = ("1991–2020 : température de l’air à Nice-Aéroport (06088001), repère régional ; "
                           "pluie à Antibes–Garoupe (06004002), repère local. Les deux séries ont 30 années "
                           "complètes pour novembre. Ces moyennes ne prévoient pas votre météo.")
        else:
            explanation = ("1991–2020: air temperature from Nice Airport (06088001), a regional reference; "
                           "rainfall from Antibes–Garoupe (06004002), a local reference. Each series has 30 "
                           "complete Novembers. These averages cannot forecast your weather.")
    return (f'<section><h2>{heading}</h2><p>{explanation}</p>'
            f'<ul><li>{temperature} · {temp} °C</li><li>{precipitation} · {rain} mm</li></ul>'
            f'<p>{link(DATASET, license_label)}</p></section>')


def claim_window(claim, source):
    if "through" not in claim:
        return source
    end = parse_date(claim["through"])
    check(end >= source.reviewed_on, "Claim ended before its source review")
    return replace(source, expires_on=min(end, source.expires_on))


def render_claim(claim, sources, lang, today, pages_source):
    source = claim_window(claim, sources[claim["source"]])
    text = localized(claim["text"])
    withdraw = claim.get("withdraw", False)
    check(type(withdraw) is bool and (not withdraw or ("through" in claim and "fallback" not in claim)),
          "Withdrawing claim must have an explicit end and no fallback")
    fallback = None if withdraw else localized(claim["fallback"])
    check(fallback is None or text != fallback, "Travel claim needs a distinct fallback")
    checked = "Source vérifiée jusqu’au" if lang == "fr" else "Source review valid through"
    fresh = f'<p>{escape(text[lang])}</p><p><small>{checked} {date_label(source.expires_on, lang)}.</small></p>'
    references = [link(source.url, source.publisher)]
    if claim.get("orders"):
        references.append(link(ORDERS, "Arrêtés municipaux" if lang == "fr" else "Municipal orders"))
    reference_text = f'<p>{" · ".join(references)}</p>'
    if withdraw:
        fresh += reference_text
        stale, suffix = "", ""
    else:
        stale, suffix = f'<p>{escape(fallback[lang])}</p>', reference_text
    if pages_source:
        markup = (f"{{% if travel_day >= {source.reviewed_on:%Y%m%d} and travel_day <= {source.expires_on:%Y%m%d} %}}"
                  f"{fresh}{{% else %}}{stale}{{% endif %}}")
    else:
        markup = fresh if source.current(today) else stale
    return markup + suffix


def render_section(section, sources, lang, today, pages_source):
    heading = escape(localized(section["title"])[lang])
    check(section["claims"], "Travel section needs reviewed evidence")
    cards = [render_claim(claim, sources, lang, today, pages_source) for claim in section["claims"]]
    if "columns" in section:
        check(len(section["columns"]) == 2 and len(cards) >= 2, "Comparison needs two columns and multiple choices")
        headings = "".join(f'<th scope="col">{escape(localized(col)[lang])}</th>' for col in section["columns"])
        rows = "".join(f'<tr><th scope="row">{escape(localized(claim["label"])[lang])}</th><td>{card}</td></tr>'
                       for claim, card in zip(section["claims"], cards))
        cards = (f'<table class="travel-choices" aria-label="{heading}"><thead><tr>{headings}</tr></thead>'
                 f'<tbody>{rows}</tbody></table>')
    else:
        cards = "".join(cards)
    return f'<section><h2>{heading}</h2>{cards}</section>'


def render(raw, guide, sources, lang, today, pages_source):
    sections = [comparison_section(guide["comparison"], lang)] if guide["cohort"] == "P" else []
    if guide["cohort"] == "Q":
        sections.append(profile_section(guide["profile"], lang,
                                        lambda claim: render_claim(claim, sources, lang, today, pages_source)))
    for section in guide["sections"]:
        sections.append(render_section(section, sources, lang, today, pages_source))
    if guide.get("month"):
        sections.append(climate_section(raw["climate"], guide["month"], lang))
    related = []
    for key in guide["related"]:
        if key in RELATED:
            route, title = RELATED[key][lang]
        else:
            record = raw["guides"][key]["locales"][lang]
            route, title = record["route"], record["title"]
        related.append(f"<li>{link(route, title)}</li>")
    heading = "Pour compléter votre séjour" if lang == "fr" else "More for your stay"
    return "".join(sections) + f'<section><h2>{heading}</h2><ul>{"".join(related)}</ul></section>'


def select(raw, scope, today, *, pages_source):
    check(raw["version"] == 1, "Unknown travel guide schema")
    guides = raw["guides"]
    check(set(guides) == set().union(*COHORTS.values()), "Unexpected travel guide owner")
    routes = {key: {lang: page["route"] for lang, page in guide["locales"].items()}
              for key, guide in guides.items()}
    check(scope == {"version": 1, "routes": routes}, "Travel release scope must pin the exact canonical routes")
    sources = read_sources(raw["sources"])
    validate_climate(raw["climate"])
    result, report = [], {}
    for key, guide in guides.items():
        check(key in COHORTS[guide["cohort"]] and set(guide["locales"]) == set(LOCALES)
              and guide["sections"] and all(not page.get("aliases") for page in guide["locales"].values()),
              f"Invalid travel guide: {key}")
        check(guide.get("month") == (int(key.rsplit("-", 1)[1]) if guide["cohort"] == "M" else None),
              "Mismatched climate month")
        if guide["cohort"] == "P":
            validate_comparison(guide)
        copy = {lang: render(raw, guide, sources, lang, today, pages_source) for lang in LOCALES}
        family = {"id": key, "intent": f'{key}-travel-guide', "template": "travel", "parent": "/about.html",
                  "locales": guide["locales"], "travel_pages_source": pages_source,
                  "approval": {"content_reviewed": True, "index_release": False}}
        if "links_from" in guide:
            family["links_from"] = {owner: localized(labels) for owner, labels in guide["links_from"].items()}
        family["choice_table"] = any("columns" in section for section in guide["sections"])
        result.append((family, copy))
        windows = [claim_window(claim, sources[claim["source"]]) for section in guide["sections"] for claim in section["claims"]]
        if guide["cohort"] == "Q":
            windows += [claim_window(claim, sources[claim["source"]]) for claim in guide["profile"]["evidence"]]
        report[key] = {"cohort": guide["cohort"], "current_claims": sum(window.current(today) for window in windows),
                       "release_candidate": True}
    return result, report
