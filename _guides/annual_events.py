"""Shared K/L annual routes with separate date and access review windows."""
from html import escape
from urllib.parse import urlsplit

from cannes_events import date_label, link
from pipeline import check, parse_date
from routes import ID, LOCALES

HOSTS = {
    "K": {"jazzajuan.com", "www.voilesdantibes.com", "www.antibesartfair.com",
          "www.ville-grasse.fr", "www.paysdegrassetourisme.fr"},
    "M": {"cotedazurfrance.fr", "www.antibes-juanlespins.com"},
    "L": {"montecarlotennismasters.com", "acm.mc", "www.marathon06.com"},
}
DECISION_HOSTS = {**HOSTS, "K": HOSTS["K"] | {"www.antibesjuanlespins.com"},
                  "M": HOSTS["M"] | {"musees-nationaux-alpesmaritimes.fr"}}
RELEASE_IDS = {
    "M": {"riviera-museum-weekend"},
    "K": {"jazz-a-juan", "voiles-antibes", "antibes-art-fair", "grasse-expo-rose"},
    "L": {"monte-carlo-masters", "monaco-grand-prix", "nice-cannes-marathon"},
}


def dated(active, fallback, day, first, last, jekyll):
    if jekyll:
        return (f"{{% if annual_day >= {first:%Y%m%d} and annual_day <= {last:%Y%m%d} %}}"
                + active + "{% else %}" + fallback + "{% endif %}")
    return active if first <= day <= last else fallback


def review_decisions(event):
    decisions = event.get("decision_support", [])
    check(isinstance(decisions, list) and len(decisions) <= 5, "Invalid visitor decision list")
    seen = set()
    for entry in decisions:
        check(set(entry) == {"id", "url", "label", "reviewed_on", "review_until", "text", "fallback"},
              "Invalid visitor decision record")
        key, u = entry["id"], urlsplit(entry["url"])
        check(ID.fullmatch(key) and key not in seen and u.scheme == "https"
              and u.netloc in DECISION_HOSTS[event["lane"]], "Unverified or duplicate visitor decision source")
        seen.add(key)
        first, last = map(parse_date, (entry["reviewed_on"], entry["review_until"]))
        check(0 <= (last-first).days <= 30, "Invalid visitor decision review window")
        if event["dates"]:
            check(last <= parse_date(event["dates"][-1]), "Visitor decision extends beyond edition")
        for field in ("label", "text", "fallback"):
            value = entry[field]
            check(set(value) == set(LOCALES) and all(isinstance(x, str) and x.strip() for x in value.values())
                  and value["en"] != value["fr"], "Missing visitor decision translation")
        check(entry["text"] != entry["fallback"], "Visitor decision must have a distinct expired fallback")
    return decisions


def select(raw, today, *, approval=None, pages_source=False):
    check(raw["version"] == 1, "Unknown annual event schema")
    check(not pages_source or approval is not None, "Annual Pages export requires a pin")
    events, ids, result, statuses = raw["events"], set(), [], {}
    for event in events:
        key, lane = event["id"], event["lane"]
        check(ID.fullmatch(key) and key not in ids and lane in HOSTS, "Invalid or duplicate annual event")
        ids.add(key)
        check(set(event["locales"]) == set(LOCALES), "Annual event requires EN and FR")
        for field in ("official", "access"):
            u = urlsplit(event[field])
            check(u.scheme == "https" and u.netloc in HOSTS[lane], "Unofficial annual event source")
    if approval is not None:
        actual = {e["id"]: {lang: page["route"] for lang, page in e["locales"].items()} for e in events}
        check(approval == {"version": 1, "routes": actual}
              and all({e["id"] for e in events if e["lane"] == lane} == expected
                      for lane, expected in RELEASE_IDS.items()), "Annual release must pin the exact cohort")
    for event in events:
        key, lane = event["id"], event["lane"]
        reviewed, date_until, access_until = (parse_date(event[k]) for k in
            ("reviewed_on", "date_review_until", "access_review_until"))
        check(all(0 <= (last - reviewed).days <= 30 for last in (date_until, access_until)),
              "Invalid annual evidence window")
        bounds = event["dates"]
        if bounds is not None:
            start, end = map(parse_date, bounds)
            check(reviewed <= start <= end and (end - start).days <= 31, "Invalid future edition")
            date_until = min(date_until, end)
            access_until = min(access_until, end)
        decisions = review_decisions(event)
        body, localized = {}, {}
        for lang in LOCALES:
            fr, page = lang == "fr", event["locales"][lang]
            missing = ("Vérifiez les dates de la prochaine édition auprès de l’organisateur."
                       if fr else "Check the organiser for the next edition’s dates.")
            current = missing
            if bounds is not None:
                current = date_label(start, lang)
                if start != end:
                    current += " – " + date_label(end, lang)
            dates = dated(current, missing, today, reviewed, date_until, pages_source) if bounds else missing
            venue = ("Lieu indiqué : " if fr else "Listed venue: ") + escape(event["venue"])
            access = f"<p>{venue}</p><p>{escape(page['intro'])}</p><p>{escape(page['planning'])}</p>"
            later = ("Revérifiez l’accès, les horaires et les conditions auprès de l’organisateur."
                     if fr else "Recheck access, opening times and event conditions with the organiser.")
            access = dated(access, f"<p>{later}</p>", today, reviewed, access_until, pages_source)
            official = link(event["official"], "Programme officiel" if fr else "Official programme")
            practical = link(event["access"], "Informations pratiques" if fr else "Visit information")
            choices = ""
            if decisions:
                heading = "Choisir son accès et son billet" if fr else "Choose your ticket and access"
                items = []
                for entry in decisions:
                    first, last = map(parse_date, (entry["reviewed_on"], entry["review_until"]))
                    active = f'<p>{escape(entry["text"][lang])}</p>'
                    expired = f'<p>{escape(entry["fallback"][lang])}</p>'
                    items.append("<li>" + dated(active, expired, today, first, last, pages_source)
                                 + f'<p>{link(entry["url"], entry["label"][lang])}</p></li>')
                choices = f'<section class="annual-visitor-decisions"><h2>{heading}</h2><ul>' + "".join(items) + "</ul></section>"
            related = [link(x["locales"][lang]["route"], x["name"])
                       for x in events if key != x["id"] and lane == x["lane"]]
            path = "/fr/guides/antibes-sans-voiture.html" if fr else "/guides/antibes-without-car.html"
            related.append(link(path, "Antibes sans voiture" if fr else "Antibes without a car"))
            body[lang] = (
                f'<section><h2>{"Prochaine édition" if fr else "Next edition"}</h2><p>{dates}</p>'
                f'{access}<p>{official} · {practical}</p></section>' + choices +
                f'<section><h2>{"À consulter aussi" if fr else "Related planning"}</h2><ul>'
                + "".join(f"<li>{item}</li>" for item in related) + "</ul></section>"
            )
            localized[lang] = {
                **page,
                "intro": ("Préparez vos déplacements et vérifiez les conditions d’entrée séparément de votre hébergement."
                          if fr else "Plan travel and check event access separately from accommodation."),
                "planning": ("Recontrôlez les transports pour votre jour de visite, y compris le retour."
                             if fr else "Recheck transport for your visit date, including the return."),
            }
        family = {"id": key, "intent": f"{key}-annual-visit", "template": "festive", "annual": True,
                  "parent": "/about.html", "locales": localized,
                  "approval": {"content_reviewed": approval is not None, "index_release": approval is not None}}
        if "links_from" in event:
            check(all(ID.fullmatch(owner) and set(labels) == set(LOCALES)
                      and all(isinstance(x, str) and x.strip() for x in labels.values())
                      and labels["en"] != labels["fr"]
                      for owner, labels in event["links_from"].items()), "Invalid annual discovery link")
            family["links_from"] = event["links_from"]
            family["reciprocal_discovery"] = True
        result.append((family, body))
        statuses[key] = {"lane": lane, "dates_current": bounds is not None and reviewed <= today <= date_until,
                         "access_current": reviewed <= today <= access_until, "release_approved": approval is not None}
        if decisions:
            statuses[key]["decision_current"] = {entry["id"]: parse_date(entry["reviewed_on"]) <= today <= parse_date(entry["review_until"])
                                                  for entry in decisions}
    return result, statuses
