"""Compile distinct day sequences from active localized guide owners, not live tickets."""
from html import escape

from pipeline import check
from routes import LOCALES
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
DURATIONS = {2, 3, 5, 7}
THEMES = {"car-free", "culture"}


def select(config, selected):
    check(set(config) == {"version", "plans"} and config["version"] == 1, "Invalid stay-iteration schema")
    available = {family["id"]: family for family, _ in selected}
    emitted, distinct = [], set()
    for plan in config["plans"]:
        key, days, theme = plan["id"], plan["duration"], plan["theme"]
        check(type(days) is int and days in DURATIONS and theme in THEMES and len(plan["sequence"]) == days,
              f"{key}: unsupported theme or day count")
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
                           f'{anchor(day["alternate"], lang)}</p></section>')
            tools = "".join(f'<li><a href="{url}">{label}</a></li>' for url, label in SUPPORT[lang])
            return "".join(out) + f'<section class="stay-tools"><h2>{plan_label}</h2><ul>{tools}</ul></section>'
        family = {"id": key, "intent": f"plan-{days}-day-{theme}-stay-from-antibes", "template": "travel",
                  "parent": "/about.html", "locales": plan["locales"],
                  "approval": {"content_reviewed": True, "index_release": False}}
        emitted.append((family, {lang: markup(lang) for lang in LOCALES}))
    return emitted
