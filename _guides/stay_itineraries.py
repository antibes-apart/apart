"""Compile distinct day sequences from active localized guide owners, not live tickets."""
from html import escape
from urllib.parse import urlsplit

from pipeline import check, parse_date
from routes import ID, LOCALES
from semantic_navigation import localized

SUPPORT = {
    "en": (("/tools/itinerary.html","Use the itinerary planner"),
           ("/tools/holiday-budget.html","Open the holiday budget calculator")),
    "fr": (("/fr/outils/itineraire.html","Ouvrir le planificateur d’itinéraire"),
           ("/fr/outils/budget-vacances.html","Ouvrir le calculateur de budget vacances")),
}
LABELS = {
    "en": ("Day","If the main plan is unsuitable","Plan and budget"),
    "fr": ("Jour","Si l’option principale ne convient pas","Préparer le trajet et le budget"),
}
DURATIONS = {2, 3, 4, 5, 7}
THEMES = {"car-free", "culture", "short-weekend", "coast-markets", "family-car-free"}
LOCAL = {"antibes-car-free", "antibes-provencal-market", "picasso-museum-antibes", "antibes-rainy-day",
         "beach-old-town-stay-antibes", "public-beach-comparison", "nice-airport-antibes-train",
         "self-catering-holiday-antibes", "antibes-with-toddlers", "free-things-to-do-antibes"}
LOCAL_SWAPS = LOCAL | {"cap-antibes-coastal-path"}
PHASES = {"arrival", "local", "rest", "outing", "departure"}
HOSTS = {"meteofrance.com", "www.antibes-juanlespins.com", "www.antibesjuanlespins.com",
         "www.paysdegrassetourisme.fr", "www.ter.sncf.com", "www.nice.aeroport.fr", "sillages.paysdegrasse.fr"}



def select(config, selected):
    check(set(config) == {"version", "plans"} and config["version"] == 1, "Invalid stay-iteration schema")
    available = {family["id"]: family for family, _ in selected}
    emitted, distinct = [], set()
    for plan in config["plans"]:
        key, days, theme = plan["id"], plan["duration"], plan["theme"]
        check(type(days) is int and days in DURATIONS and theme in THEMES and len(plan["sequence"]) == days,
              f"{key}: unsupported theme or day count")
        flexible = theme in {"short-weekend", "coast-markets", "family-car-free"}
        if flexible:
            check(days == {"short-weekend":2,"coast-markets":7,"family-car-free":4}[theme], f"{key}: duration does not fit the intent")
            phases = [d["phase"] for d in plan["sequence"]]
            check(phases[0] == "arrival" and phases[-1] == "departure" and set(phases) <= PHASES and
                  not ({"arrival", "departure"} & set(phases[1:-1])),
                  f"{key}: distinct boundary days required")
            check(all(d["guide"] in LOCAL and d["alternate"] in LOCAL
                      for d in plan["sequence"] if d["phase"] != "outing"), f"{key}: boundary/rest must stay local")
            check(days != 7 or ("rest" in phases and phases.count("outing") >= 2
                               and all(a != "outing" or b != "outing" for a,b in zip(phases, phases[1:]))),
                  f"{key}: a week needs local breaks between separate excursions")
            if theme == "family-car-free":
                check(phases == ["arrival", "local", "outing", "departure"] and
                      plan["sequence"][2]["guide"] == "riviera-family-nature-science" and
                      plan["sequence"][2]["alternate"] in LOCAL,
                      f"{key}: family stay requires a protected local day and one age-aware outing")
        signature = tuple(day["guide"] for day in plan["sequence"])
        check(len(set(signature)) == len(signature), f"{key}: duplicate daily anchors")
        check(signature not in distinct and not any(len(prior)<len(signature) and signature[:len(prior)]==prior or
                                                    len(signature)<len(prior) and prior[:len(signature)]==signature
                                                    for prior in distinct),
              f"{key}: reused or padded itinerary sequence")
        distinct.add(signature)
        for day in plan["sequence"]:
            for name in ("label", "decision", "fallback"):
                values = localized(day[name])
                check(values["en"] != values["fr"], f"{key}: untranslated itinerary choice")
            check(day["guide"] != day["alternate"], f"{key}: fallback must be a distinct owner")
            swaps = day.get("swaps", [])
            check(isinstance(swaps, list) and len(swaps) <= 2 and
                  (not swaps or (flexible and day.get("phase") in {"outing", "local"})),
                  f"{key}: replacements must be bounded and cannot fill boundary or rest days")
            used = {day["guide"], day["alternate"]}
            for swap in swaps:
                check(set(swap) == {"guide", "rationale"} and ID.fullmatch(swap["guide"]) and
                      swap["guide"] not in used and swap["guide"] not in signature and
                      (day["phase"] == "outing" or swap["guide"] in LOCAL_SWAPS),
                      f"{key}: invalid or repeated replacement owner")
                used.add(swap["guide"])
                values = localized(swap["rationale"])
                check(values["en"] != values["fr"], f"{key}: untranslated replacement")
        regional = plan.get("regional_link")
        if regional:
            check(flexible and set(regional) == {"guide", "label"} and
                  regional["guide"] == "riviera-ter-day-trips", f"{key}: invalid regional rail link")
            localized(regional["label"])
        required = {d[x] for d in plan["sequence"] for x in ("guide","alternate")}
        if not required <= available.keys():
            continue
        def anchor(owner, lang):
            a = available[owner]["locales"][lang]
            return f'<a href="{escape(a["route"], quote=True)}">{escape(a["title"])}</a>'
        def markup(lang):
            day_name, alternate_label, plan_label = LABELS[lang]
            out = []
            for n, day in enumerate(plan["sequence"], start=1):
                out.append(f'<section class="stay-day"><h2>{day_name} {n} · {escape(day["label"][lang])}</h2>'
                           f'<p>{escape(day["decision"][lang])}</p><p>{anchor(day["guide"], lang)}</p>'
                           f'<p><strong>{alternate_label}:</strong> {escape(day["fallback"][lang])} '
                           f'{anchor(day["alternate"], lang)}</p>')
                swaps = [s for s in day.get("swaps", []) if s["guide"] in available]
                if swaps:
                    label = "Remplacer cette journée (une seule option)" if lang == "fr" else "Replace this day (choose one option)"
                    items = "".join(f'<li>{anchor(s["guide"], lang)} — {escape(s["rationale"][lang])}</li>' for s in swaps)
                    out.append(f'<div class="stay-swaps"><h3>{label}</h3><ul>{items}</ul></div>')
                out.append('</section>')
            if regional and regional["guide"] in available:
                out.append(f'<p class="stay-regional">{escape(regional["label"][lang])} '
                           f'{anchor(regional["guide"], lang)}</p>')
            tools = "".join(f'<li><a href="{url}">{label}</a></li>' for url, label in SUPPORT[lang])
            return "".join(out) + f'<section class="stay-tools"><h2>{plan_label}</h2><ul>{tools}</ul></section>'
        family = {"id": key, "intent": f"plan-{days}-day-{theme}-stay-from-antibes", "template": "travel",
                  "parent": "/about.html", "locales": plan["locales"],
                  "approval": {"content_reviewed": True, "index_release": False}}
        emitted.append((family, {lang: markup(lang) for lang in LOCALES}))
    return emitted


def options(config, selected, as_of):
    """Offer approved same-locale plans; exact weather and visiting hours stay with issuers."""
    check(set(config) == {"version","sources","options","surfaces","fallback_owner"} and config["version"] == 1,
          "Unknown itinerary options schema")
    current = {}
    for key,s in config["sources"].items():
        start,end = map(parse_date,(s["reviewed_on"],s["review_until"]))
        u = urlsplit(s["url"])
        check(ID.fullmatch(key) and 0 <= (end-start).days <= 30 and u.scheme == "https"
              and u.netloc in HOSTS and s["claim"] and s["fallback"] and s["issuer"],
              "Invalid flexible itinerary source")
        current[key] = {"current":start <= as_of <= end, "review_until":s["review_until"],
                        "dated_public_claim":False}
    owners = {family["id"]:family for family,_ in selected}
    by_plan = {o["plan"]:o for o in config["options"]}
    protected = {"/tools/itinerary.html","/tools/holiday-budget.html",
                 "/fr/outils/itineraire.html","/fr/outils/budget-vacances.html"}
    check(len(by_plan) == len(config["options"]) and all(ID.fullmatch(x) for x in by_plan),
          "Duplicate canonical itinerary options")
    check(all(set(x["sources"]) <= current.keys() for x in config["options"]), "Missing itinerary option evidence")
    check(len(set(config["surfaces"])) == len(config["surfaces"]), "Repeated itinerary option surface")
    for option in by_plan.values():
        fit = localized(option["fit"])
        check(fit["en"] != fit["fr"], "Missing translated itinerary choice")
    # Partial preview/release: do not advertise missing routes or hide every other valid plan.
    # An itinerary chooser needs at least two available plans and a selected local fallback.
    by_plan = {key: option for key, option in by_plan.items() if key in owners}
    result={}
    if len(by_plan) < 2 or config["fallback_owner"] not in owners:
        return result,current
    def a(url,label):
        return f'<a href="{escape(url,quote=True)}">{escape(label)}</a>'
    for surface in config["surfaces"]:
        if surface not in owners:
            continue
        for lang in LOCALES:
            route = owners[surface]["locales"][lang]["route"]
            check(route not in result and route not in protected, "Options cannot change existing planners or repeat")
            heading = "Choisir un rythme de séjour" if lang=="fr" else "Choose a stay rhythm"
            note = "Si le temps change, gardez une sortie en ville en réserve. Consultez la météo et vérifiez l’ouverture du lieu à votre date." if lang=="fr" else "If weather changes, keep a local alternative. Check the forecast and verify the venue for your date."
            links = []
            for plan,o in by_plan.items():
                target = owners[plan]["locales"][lang]
                label = escape(localized(o["fit"])[lang])
                links.append(f'<li>{a(target["route"],target["title"])}: {label}</li>' if plan!=surface
                             else f'<li><strong aria-current="page">{escape(target["title"])}</strong>: {label}</li>')
            fallback = owners[config["fallback_owner"]]["locales"][lang]
            weather = config["sources"]["weather-antibes"]
            facts = by_plan.get(surface,{}).get("sources", [])
            issuer_links = "".join(f'<li>{a(config["sources"][k]["url"],config["sources"][k]["issuer"])}</li>'
                                   for k in facts if k!="weather-antibes")
            fallback_link = " · " + a(fallback["route"],fallback["title"]) if fallback["route"] != route else ""
            result[route] = (f'<section class="stay-options"><h2>{heading}</h2><ul>'+"".join(links)+
                             f'</ul><p>{note} {a(weather["url"],weather["issuer"])}{fallback_link}</p>'
                             + (f"<ul>{issuer_links}</ul>" if issuer_links else "") + "</section>")
    return result,current
