"""Mission O place evidence and closure-safe local visit choices."""
from urllib.parse import urlsplit

from cannes_events import link, date_label
from pipeline import check, parse_date
from routes import ID, LOCALES


def select(raw, today):
    check(raw["version"] == 1, "Unknown local places schema")
    seen, report, selected = set(), {}, []
    for place in raw["places"]:
        key, url = place["id"], place["source"]
        parsed = urlsplit(url)
        check(ID.fullmatch(key) and key not in seen and parsed.scheme == "https"
              and parsed.netloc == "www.antibes-juanlespins.com", "Invalid place or unofficial municipal evidence")
        seen.add(key)
        check(set(place["locales"]) == set(LOCALES)
              and place["weekly"] in ([], ["monday"]) and place["fees"] == "official-only",
              "Invalid opening or fees evidence")
        reviewed, expires = (parse_date(place[k]) for k in ("reviewed_on", "expires_on"))
        check(0 <= (expires - reviewed).days <= 30, "Invalid local evidence window")
        fresh = reviewed <= today <= expires
        bound = parse_date(place["closure_until"]) if place["closure_until"] else None
        check(not bound or bound >= reviewed, "Invalid closure horizon")
        active = fresh and bound is not None and today <= bound
        bodies = {}
        for lang in LOCALES:
            fr = lang == "fr"
            label = "Accès et fermetures" if fr else "Access and closures"
            checked = ("Vérifiez les horaires, tarifs et exceptions à la source officielle."
                       if fr else "Check current hours, fees and exceptions at the official source.")
            official = link(url, "Page officielle de la Ville" if fr else "Official municipal page")
            if bound:
                official += " · " + link(
                    "https://deliberations.antibes-juanlespins.com/jsp/summary_orders.jsp?role=usager",
                    "Arrêtés municipaux récents" if fr else "Recent municipal orders",
                )
            notice = ""
            if fresh and place["weekly"]:
                notice += ("<p>Fermeture habituelle le lundi selon la Ville.</p>" if fr
                           else "<p>The city lists a regular Monday closure.</p>")
            if active:
                title = ("La Ville annonce une fermeture partielle à l’ouest jusqu’au" if fr
                         else "The city lists a partial closure on the western section through")
                notice += "<p>" + title + " " + date_label(bound, lang) + ".</p>"
            later = ("L’absence d’information récente ne signifie pas que le site est ouvert."
                     if fr else "Lack of a fresh update does not establish that the site is open.")
            if not fresh or (bound and not active):
                notice += f"<p>{later}</p>"
            itinerary = "/fr/outils/itineraire.html" if fr else "/tools/itinerary.html"
            planner = "Composer votre itinéraire" if fr else "Build your itinerary"
            bodies[lang] = (f"<section><h2>{label}</h2>{notice}<p>{checked} {official}</p></section>"
                            f"<p>{link(itinerary, planner)}</p>")
        family = {"id": key, "intent": f"{key}-local-visit", "template": "festive",
                  "parent": "/about.html", "locales": place["locales"],
                  "approval": {"content_reviewed": False, "index_release": False}}
        selected.append((family, bodies))
        report[key] = {"fresh": fresh, "partial_closure_claim_shown": active,
                       "weekly_closure_shown": fresh and bool(place["weekly"]), "release_approved": False}
    return selected, report
