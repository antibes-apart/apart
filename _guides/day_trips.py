"""Mission N deeper itineraries with first-party route and visit sources."""
from html import escape
from urllib.parse import urlsplit

from cannes_events import link
from pipeline import check, parse_date
from routes import ID, LOCALES

HOSTS = {"www.sncf-connect.com", "www.paysdegrassetourisme.fr", "www.envibus.fr",
         "www.biot-tourisme.com", "zou.maregionsud.fr", "www.saint-pauldevence.com"}


def select(raw, today):
    check(raw["version"] == 1, "Unknown day-trip evidence schema")
    seen, signatures, selected, report = set(), set(), [], {}
    for trip in raw["trips"]:
        key, legs = trip["id"], trip["legs"]
        check(ID.fullmatch(key) and key not in seen and len(legs) >= 2, "Invalid day trip or incomplete graph")
        seen.add(key)
        check(set(trip["locales"]) == set(LOCALES), "Incomplete day-trip translation")
        reviewed, expires = (parse_date(trip[k]) for k in ("reviewed_on", "expires_on"))
        check(0 <= (expires - reviewed).days <= 30, "Invalid route evidence window")
        fresh = reviewed <= today <= expires
        for url in (trip["visit"], trip["add"], *(leg[1] for leg in legs)):
            src = urlsplit(url)
            check(src.scheme == "https" and src.netloc in HOSTS, "Unofficial itinerary evidence")
        signature = tuple(leg[1] for leg in legs), trip["visit"], trip["add"]
        check(signature not in signatures and trip["visit"] != trip["add"], "Insufficiently distinct day trip")
        signatures.add(signature)
        body = {}
        for lang in LOCALES:
            fr = lang == "fr"
            rail = "/fr/guides/cote-azur-sans-voiture-ter.html" if fr else "/guides/french-riviera-without-car-ter.html"
            travel = "Trajet et correspondances" if fr else "Travel and transfers"
            short = "Version courte" if fr else "A shorter visit"
            full = "Journée complète" if fr else "A full day"
            check(trip["short"][lang].strip() and trip["full"][lang].strip()
                  and trip["short"][lang] != trip["full"][lang], "Provide both distinct itinerary options")
            info = "Source officielle" if fr else "Official source"
            review = "Revérifiez les correspondances auprès des transporteurs." if fr else "Recheck transfers directly with the operators."
            mobility = ("Accessibilité du trajet complet non confirmée. Vérifiez chaque étape selon vos besoins."
                        if fr else "End-to-end accessibility is unconfirmed. Verify each leg for your needs.")
            routes = "".join(f"<li>{escape(leg[2 if not fr else 3]) if fresh else review} · {link(leg[1], info)}</li>"
                             for leg in legs)
            body[lang] = (
                f'<section><h2>{travel}</h2><ol>{routes}</ol><p>{mobility}</p></section>'
                f'<section><h2>{short}</h2><p>{escape(trip["short"][lang])} · {link(trip["visit"], info)}</p></section>'
                f'<section><h2>{full}</h2><p>{escape(trip["full"][lang])} · {link(trip["add"], info)}</p></section>'
                f'<p>{link(rail, "Comparer les excursions en train" if fr else "Compare regional rail trips")}</p>'
            )
        family = {"id": key, "intent": f"{key}-deeper-day-trip", "template": "festive",
                  "parent": "/about.html", "locales": trip["locales"],
                  "approval": {"content_reviewed": False, "index_release": False}}
        selected.append((family, body))
        report[key] = {"route_evidence_current": fresh, "release_approved": False}
    return selected, report
