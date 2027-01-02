"""Source-reviewed bilingual Cannes event travel previews (Mission J)."""
from html import escape
from datetime import timedelta
from urllib.parse import urlsplit

from pipeline import check, parse_date
from routes import ID, LOCALES

HOSTS = {"www.mipim.com", "www.palaisdesfestivals.com", "www.festival-cannes.com",
         "www.canneslions.com", "www.mipcom.com", "www.cannesyachtingfestival.com",
         "www.sncf-connect.com", "www.marchedufilm.com"}
COPY = {
    "en": {
        "venue": "Where and when", "access": "Event access", "travel": "From Antibes by train",
        "rail": "Use the Antibes–Cannes train and check the route from Cannes station to your actual venue. Check the return for your own date before booking nights; do not assume there is a late train.",
        "out": "Outbound trains", "back": "Return trains", "dates": "Announced dates",
        "unconfirmed": "Check the applicable dates with the organiser.",
        "stale": "Recheck the current edition with the organiser before making plans.",
        "official": "Official event information", "other": "Other official information",
        "compare": "Compare Riviera train day trips",
        "guide": "/guides/french-riviera-without-car-ter.html",
    },
    "fr": {
        "venue": "Lieu et dates", "access": "Accès à l’événement", "travel": "Depuis Antibes en train",
        "rail": "Prenez le train Antibes–Cannes et vérifiez le trajet depuis la gare de Cannes jusqu’à votre lieu de rendez-vous. Contrôlez le retour pour votre date avant de réserver vos nuitées, sans supposer qu’un train circule tard.",
        "out": "Trains à l’aller", "back": "Trains au retour", "dates": "Dates annoncées",
        "unconfirmed": "Vérifiez les dates qui vous concernent auprès de l’organisateur.",
        "stale": "Revérifiez l’édition en cours auprès de l’organisateur avant de planifier le séjour.",
        "official": "Informations officielles", "other": "Autre source officielle",
        "compare": "Comparer les excursions en train sur la Côte d’Azur",
        "guide": "/fr/guides/cote-azur-sans-voiture-ter.html",
    },
}


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def enquiry_link(start, end, locale):
    """Offer editable whole-event dates, never an availability or booking claim."""
    from urllib.parse import urlencode
    departure = end + timedelta(days=1)
    query = {"arrival": start.isoformat(), "departure": departure.isoformat()}
    if locale == "fr":
        query = {"lang": "fr", **query}
    label = ("Utiliser ces dates comme point de départ" if locale == "fr"
             else "Use these event dates as a starting point")
    return f'<p><a data-event-enquiry href="{escape("/contact.html?" + urlencode(query) + "#enquiry")}">{label}</a></p>'


def date_label(day, locale):
    label = day.isoformat() if locale == "en" else day.strftime("%d/%m/%Y")
    return f'<time datetime="{day.isoformat()}">{label}</time>'


def select(raw, as_of, *, approval=None, pages_source=False):
    check(raw["version"] == 1, "Unknown Cannes evidence schema")
    base_reviewed, base_expires = (parse_date(raw[key]) for key in ("reviewed_on", "expires_on"))
    check(0 <= (base_expires - base_reviewed).days <= 30, "Invalid Cannes source review window")
    reviews = raw.get("event_reviews", {})
    check(isinstance(reviews, dict) and set(reviews) <= {e["id"] for e in raw["events"]},
          "Unknown Cannes event review")
    check(not pages_source or approval is not None, "Pages source needs Cannes release approval")
    if approval is not None:
        approved_routes = {e["id"]: {lang: page["route"] for lang, page in e["locales"].items()}
                           for e in raw["events"]}
        check(approval == {"version": 1, "routes": approved_routes}
              and set(approved_routes) == {"mipim", "film", "lions", "mipcom", "yacht"},
              "Cannes release approval must pin the exact cohort")
        check(next(e for e in raw["events"] if e["id"] == "mipim")["dates"] is None,
              "MIPIM must remain date-free")
    sources = raw["sources"]
    for key, (name, url) in sources.items():
        parsed = urlsplit(url)
        check(name.strip() and parsed.scheme == "https" and parsed.netloc in HOSTS
              and not parsed.fragment, f"Unofficial Cannes source: {key}")
    check({"out", "back"} <= sources.keys(), "Both rail directions require sources")
    ids, selected, report = set(), [], {}
    for event in raw["events"]:
        key = event["id"]
        windows = [(base_reviewed, base_expires)]
        if key in reviews:
            review = reviews[key]
            check(set(review) == {"reviewed_on", "expires_on"}, "Invalid event review")
            first, last = (parse_date(review[k]) for k in ("reviewed_on", "expires_on"))
            check(base_expires < first <= last and (last - first).days <= 30,
                  "Invalid scoped Cannes review window")
            windows.append((first, last))
        reviewed, expires = next(((a, b) for a, b in reversed(windows) if a <= as_of), windows[0])
        fresh = any(a <= as_of <= b for a, b in windows)
        check(ID.fullmatch(key) and key not in ids, f"Invalid or duplicate event: {key}")
        ids.add(key)
        check(set(event["locales"]) == set(LOCALES) and event["name"].strip() and event["venue"].strip(),
              f"Incomplete Cannes event: {key}")
        check(event["source"] in sources and set(event["extra"]) <= sources.keys()
              and event["source"] not in {"out", "back"}, f"Missing event source: {key}")
        bounds = event["dates"]
        if bounds is not None:
            start, end = map(parse_date, bounds)
            check(start <= end and (end - start).days <= 31, f"Invalid edition dates: {key}")
        state = ("stale" if not fresh or (bounds is not None and as_of > end)
                 else "confirmed" if bounds is not None else "unconfirmed")
        body = {}
        for locale, page in event["locales"].items():
            check(page["access"].strip(), f"Missing {locale} access guidance: {key}")
            t = COPY[locale]
            official = link(sources[event["source"]][1], t["official"])
            extra = " · ".join(link(sources[k][1], sources[k][0]) for k in event["extra"])
            if extra:
                official += " · " + extra
            rail = " · ".join(link(sources[k][1], t[k]) for k in ("out", "back"))
            rail += " · " + link(t["guide"], t["compare"])

            def edition_html(day):
                active = any(a <= day <= b for a, b in windows) and (bounds is None or day <= end)
                if active and bounds is not None:
                    schedule = f'{t["dates"]}: {date_label(start, locale)} – {date_label(end, locale)}.'
                else:
                    schedule = t["unconfirmed"] if active else t["stale"]
                venue = f'{escape(event["venue"])}. ' if active else ""
                access = escape(page["access"]) if active else t["stale"]
                enquiry = (enquiry_link(start, end, locale)
                           if active and bounds and event.get("suggest_enquiry") is True else "")
                comparison = ""
                if active and key == "film" and event.get("stay_comparison"):
                    heading = "Comparer les bases de séjour" if locale == "fr" else "Compare places to stay"
                    comparison = (f'<section class="film-stay-comparison"><h2>{heading}</h2>'
                                  f'<p>{escape(event["stay_comparison"][locale])}</p><p>{rail}</p></section>')
                return (f'<section><h2>{t["venue"]}</h2><p>{venue}{schedule}</p>'
                        f'<p>{official}</p></section>'
                        f'<section><h2>{t["access"]}</h2><p>{access}</p>{enquiry}</section>{comparison}')

            if pages_source:
                active = edition_html(windows[-1][0])
                stale = edition_html(windows[-1][1] + timedelta(days=1))
                if active == stale:
                    edition = stale
                else:
                    parts = []
                    for first, last in windows:
                        deadline = last if bounds is None else min(last, end)
                        parts.append(f"{{% if cannes_day >= {first:%Y%m%d} and cannes_day <= {deadline:%Y%m%d} %}}"
                                     if not parts else
                                     f"{{% elsif cannes_day >= {first:%Y%m%d} and cannes_day <= {deadline:%Y%m%d} %}}")
                        parts.append(active)
                    edition = "".join(parts) + "{% else %}" + stale + "{% endif %}"
            else:
                edition = edition_html(as_of)
            body[locale] = edition + f'<section><h2>{t["travel"]}</h2><p>{t["rail"]}</p><p>{rail}</p></section>'
        family = {"id": key, "intent": f"{key}-stay-from-antibes", "template": "festive",
                  "parent": "/about.html", "locales": event["locales"],
                  "approval": {"content_reviewed": approval is not None, "index_release": approval is not None}}
        selected.append((family, body))
        report[key] = {"edition_state": state, "emitted": True, "release_approved": approval is not None,
                       "evidence_reviewed": reviewed.isoformat(), "evidence_expires": expires.isoformat()}
    return selected, report
