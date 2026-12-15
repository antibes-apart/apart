"""Mission K annual events: durable route identities and scoped edition dates."""
from html import escape
from urllib.parse import urlsplit

from cannes_events import date_label, link
from pipeline import check, parse_date
from routes import ID, LOCALES

HOSTS = {"jazzajuan.com", "www.voilesdantibes.com", "www.antibesartfair.com",
         "www.ville-grasse.fr", "www.paysdegrassetourisme.fr"}


def select(raw, today):
    check(raw["version"] == 1, "Unknown local events schema")
    reviewed, expires = (parse_date(raw[k]) for k in ("reviewed_on", "expires_on"))
    check(0 <= (expires - reviewed).days <= 30, "Invalid local evidence review window")
    fresh = reviewed <= today <= expires
    events, ids, result, statuses = raw["events"], set(), [], {}
    for event in events:
        key = event["id"]
        check(ID.fullmatch(key) and key not in ids, "Invalid or duplicate local event")
        ids.add(key)
        check(set(event["locales"]) == set(LOCALES), "Local event requires EN and FR")
        for field in ("official", "access"):
            u = urlsplit(event[field])
            check(u.scheme == "https" and u.netloc in HOSTS, "Unofficial local event source")
        bounds = event["dates"]
        if bounds is not None:
            start, end = map(parse_date, bounds)
            check(reviewed <= start <= end and (end - start).days <= 31, "Invalid future edition")
        state = ("stale" if not fresh or (bounds is not None and today > end)
                 else "confirmed" if bounds is not None else "unannounced")
        body = {}
        for lang in LOCALES:
            fr = lang == "fr"
            status = ("Dates de la prochaine édition non affichées ici. Vérifiez le programme officiel."
                      if fr else "Next edition dates are not shown here. Check the organiser’s programme.")
            if state == "confirmed":
                status = f"{date_label(start, lang)} – {date_label(end, lang)}"
            nearby = "Autres événements près d’Antibes" if fr else "Other events near Antibes"
            rail = "/fr/guides/antibes-sans-voiture.html" if fr else "/guides/antibes-without-car.html"
            related = [link(x["locales"][lang]["route"], x["name"]) for x in events if key != x["id"]]
            related.append(link(rail, "Antibes sans voiture" if fr else "Antibes without a car"))
            body[lang] = (
                f'<section><h2>{"Prochaine édition" if fr else "Next edition"}</h2><p>{status}</p>'
                f'<p>{escape(event["venue"])} · {link(event["official"], "Programme officiel" if fr else "Official programme")}'
                f' · {link(event["access"], "Informations pratiques" if fr else "Visit information")}</p></section>'
                f'<section><h2>{nearby}</h2><ul>'
                + "".join(f"<li>{item}</li>" for item in related) + "</ul></section>"
            )
        family = {"id": key, "intent": f"{key}-visit", "template": "festive",
                  "parent": "/about.html", "locales": event["locales"],
                  "approval": {"content_reviewed": False, "index_release": False}}
        result.append((family, body))
        statuses[key] = {"edition_state": state, "emitted": True, "release_approved": False}
    return result, statuses
