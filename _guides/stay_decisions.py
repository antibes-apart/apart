"""Generate high-intent stay owners and same-locale, read-only planning navigation."""
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

from pipeline import check, parse_date
from routes import ID, LOCALES
from semantic_navigation import localized

SUPPORT = {
    "en": ("/tools/itinerary.html", "Open the itinerary planner", "/contact.html#enquiry", "Send an accommodation inquiry"),
    "fr": ("/fr/outils/itineraire.html", "Ouvrir le planificateur d’itinéraire", "/contact.html?lang=fr#enquiry", "Envoyer une demande de séjour"),
}
ORIGIN_HOSTS = {"www.antibesjuanlespins.com", "www.sncf-connect.com", "www.apartantibes.com"}


def anchor(href, label):
    return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'


def text(item, lang):
    values = localized(item)
    check(values["en"] != values["fr"], "Stay decision requires specific localized text")
    return escape(values[lang])



def trip_support(entry, lang):
    """Visible links and answers, with matching breadcrumb markup, not booking claims."""
    fr = lang == "fr"
    p = entry["locales"][lang]
    origin = "https://www.apartantibes.com"
    trail = (
        ("Accueil" if fr else "Home", "/"),
        ("Guides et appartement" if fr else "Travel guides and apartment", "/about.html"),
        (p["title"], p["route"]),
    )
    schema = {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":i,"name": label,"item":origin+path}
        for i,(label,path) in enumerate(trail,1)]}
    payload = json.dumps(schema, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c")
    html = "".join(f"<li>{anchor(path,label)}</li>" for label,path in trail[:-1])
    html += f'<li aria-current="page">{escape(trail[-1][0])}</li>'
    label = "Fil d’Ariane" if fr else "Breadcrumb"
    crumbs = f'<nav class="stay-breadcrumb" aria-label="{label}"><ol>{html}</ol></nav>'
    faq_title = "Questions avant d’écrire à l’hôte" if fr else "Questions before contacting the host"
    items = "".join(f'<dt>{text(pair["q"],lang)}</dt><dd>{text(pair["a"],lang)}</dd>'
                    for pair in entry["questions"])
    planner,planner_label,_,_ = SUPPORT[lang]
    property_link = anchor("/", "Voir les photos et équipements de l’appartement" if fr else "See the apartment photos and facilities")
    faq = (f'<section class="stay-questions"><h2>{faq_title}</h2><dl>{items}</dl>'
           f'<ul><li>{property_link}</li><li>{anchor(planner,planner_label)}</li></ul></section>')
    return crumbs + f'<script type="application/ld+json">{payload}</script>', faq

def select(config, selected, as_of, home):
    check(set(config) == {"version", "sources", "pages", "modules"} and config["version"] == 1,
          "Unknown stay-decision schema")
    owners = {family["id"]: family for family, _ in selected}
    sources = {}
    evidence = {}
    for key, s in config["sources"].items():
        url = urlsplit(s["url"])
        reviewed, review_due = map(parse_date, (s["reviewed_on"], s["review_until"]))
        check(ID.fullmatch(key) and url.scheme == "https" and url.netloc in ORIGIN_HOSTS
              and s["issuer"] and s["claim"] and s["fallback"] and reviewed <= review_due,
              "Invalid stay-decision source record")
        for marker in s.get("home_markers", []):
            check(url.netloc == "www.apartantibes.com" and marker in home, "Owner property claim missing from Home")
        sources[key] = s
        evidence[key] = {"current": reviewed <= as_of <= review_due, "review_until": s["review_until"],
                         "dated_public_claim": False}
    families, insertions, new_owners = [], {}, set()
    for entry in config["pages"]:
        key, required, fact_keys = entry["id"], entry["guides"], entry["sources"]
        check(ID.fullmatch(key) and key not in owners and key not in new_owners, "Duplicate stay decision")
        new_owners.add(key)
        check(len(set(required)) == len(required) >= 2 and set(fact_keys) <= sources.keys(),
              "A stay decision needs distinct guide owners and evidence")
        if not set(required) <= owners.keys():
            continue
        check(len(entry["choices"]) >= 2, "A stay decision needs two meaningful choices")
        contents = {}
        for lang in LOCALES:
            fr = lang == "fr"
            links = []
            for guide in required:
                p = owners[guide]["locales"][lang]
                links.append(anchor(p["route"], p["title"]))
            for fact in fact_keys:
                s = sources[fact]
                links.append(anchor(s["url"], s.get("labels", {}).get(lang,s["issuer"])))
            controls = "".join(f"<h3>{text(c['label'],lang)}</h3><p>{text(c['advice'],lang)}</p>" for c in entry["choices"])
            planned = "Préparer votre séjour" if fr else "Plan your stay"
            breadcrumbs, questions = trip_support(entry,lang)
            contents[lang] = (breadcrumbs + f'<section class="stay-decisions"><h2>{planned}</h2>{controls}'
                              + "<ul>" + "".join(f"<li>{link}</li>" for link in links) + "</ul></section>" + questions)
        p = {"id": key, "intent": f"{key}-accommodation-decision", "template": "travel", "parent": "/about.html",
             "locales": entry["locales"], "approval": {"content_reviewed": True, "index_release": False}}
        owners[key] = p
        families.append((p, contents))
    emitted = set()
    for mod in config["modules"]:
        owner, decision = mod["owner"], mod["decision"]
        check(owner not in emitted and owner != decision and decision in new_owners, "Invalid stay-planning module")
        emitted.add(owner)
        fact = mod.get("source")
        check(fact is None or fact in sources, "Unknown module evidence")
        if {owner, decision} - owners.keys():
            continue
        for lang in LOCALES:
            planner, planner_label, inquiry, inquiry_label = SUPPORT[lang]
            p, target = owners[owner]["locales"][lang], owners[decision]["locales"][lang]
            fr = lang == "fr"
            label = "Votre séjour à Antibes" if fr else "Your stay in Antibes"
            support = f'<li>{anchor(sources[fact]["url"], sources[fact]["issuer"])}</li>' if fact else ""
            facts_title = "Appartement : photos et équipements" if fr else "Apartment photos and facilities"
            note = ("La demande ne réserve pas de dates." if fr else "An inquiry does not reserve dates.")
            insertions[p["route"]] = (
                f'<section class="stay-planning"><h2>{label}</h2><p>{text(mod["advice"],lang)}</p><ul>'
                f'<li>{anchor(target["route"], target["title"])}</li><li>{anchor("/",facts_title)}</li>'
                f'<li>{anchor(planner,planner_label)}</li>{support}<li>{anchor(inquiry,inquiry_label)}. {note}</li></ul></section>')
    return families, insertions, evidence
