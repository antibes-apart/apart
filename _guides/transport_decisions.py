"""Typed transport leg and source graph compiled into practical, evergreen stay choices."""
from html import escape
from urllib.parse import urlsplit

from pipeline import check, parse_date
from routes import ID, LOCALES
from stay_decisions import anchor, text, SUPPORT

KINDS = {"rail-station", "bus-stop", "terminal", "place", "transfer", "parking"}
MODES = {"rail", "local-connection", "terminal-transfer", "operator-lookup"}
HOSTS = {"www.antibes-juanlespins.com", "www.ter.sncf.com", "www.sncf-connect.com",
         "www.nice.aeroport.fr", "www.paysdegrassetourisme.fr", "www.biot-tourisme.com",
         "www.envibus.fr", "www.apartantibes.com"}


def select(config, selected, day, home, *, pages_source=False):
    check(set(config) == {"version","sources","nodes","legs","decision","modules"} and config["version"] == 1,
          "Unknown transport-decision schema")
    sources, nodes, legs = (config[k] for k in ("sources","nodes","legs"))
    owners = {family["id"]:family for family,_ in selected}
    report = {}
    check('> No parking available.</p>' in home, "Owner parking statement changed: re-review")
    for key,s in sources.items():
        first,last = map(parse_date,(s["reviewed_on"],s["review_until"]))
        check(bool(ID.fullmatch(key)) and 0 <= (last-first).days <= 30, "Invalid source review window")
        check(s["claim"] and s["fallback"] and s["issuer"], "Missing transport evidence note")
        for lang in LOCALES:
            u=urlsplit(s["urls"][lang])
            check(u.scheme=="https" and u.netloc in HOSTS and not u.fragment, "Unverified travel operator")
        report[key] = {"current":first<=day<=last,"review_until":s["review_until"],"dated_public_claim":False}
    for key,n in nodes.items():
        check(ID.fullmatch(key) and n["kind"] in KINDS and n["source"] in sources, "Unknown transport node")
    for key,x in legs.items():
        check(ID.fullmatch(key) and x["from"]!=x["to"] and {x["from"],x["to"]} <= nodes.keys(),
              "Unknown or self-loop transport leg")
        check(x["mode"] in MODES and x["source"] in sources,"Unknown transport leg source")
        check(set(x)=={"from","to","mode","source"},"Leg must not invent distance, fare or schedule")
    p=config["decision"]
    check(ID.fullmatch(p["id"]) and p["id"] not in owners,"Duplicate transport decision")
    if set(p["guides"]) - owners.keys():
        return [],{},report

    def source(key,lang):
        s=sources[key]
        return anchor(s["urls"][lang],s["issuer"])

    def nav(item,lang):
        planner,planner_label,inquiry,inquiry_label=SUPPORT[lang]
        return ("<ul>"
                + "".join(f"<li>{source(k,lang)}</li>" for k in item["sources"])
                + f"<li>{anchor(planner,planner_label)}</li><li>{anchor(inquiry,inquiry_label)}</li></ul>")

    def blocks(item,lang):
        return "".join(f"<h3>{text(c['title'],lang)}</h3><p>{text(c['body'],lang)}</p>" for c in item["choices"])

    def leg_list(keys,lang):
        out=[]
        for key in keys:
            l=legs[key]
            start=escape(nodes[l["from"]]["label"][lang])
            end=escape(nodes[l["to"]]["label"][lang])
            out.append(f'<li>{start} → {end}: {source(l["source"],lang)}</li>')
        return "<ul>"+"".join(out)+"</ul>" if out else ""

    # Parking uses the same expiry/fallback renderer as travel guide claims.
    # This leaves the original transport graph and its evergreen claims intact.
    from travel_guides import read_sources, render_section
    parking = p.get("parking")
    if parking:
        check(set(parking) == {"heading", "columns", "sources", "claims"},
              "Unknown parking choice schema")
        parking_sources = read_sources(parking["sources"])
        parking_section = {**parking, "title": parking["heading"]}
        for key, evidence in parking_sources.items():
            report["parking-" + key] = {"current": evidence.current(day),
                                         "review_until": str(evidence.expires_on),
                                         "dated_public_claim": True}
    html={}
    for lang in LOCALES:
        guide_links = "".join(f'<li>{anchor(owners[k]["locales"][lang]["route"], owners[k]["locales"][lang]["title"])}</li>'
                              for k in p["guides"])
        html[lang] = (f'<section class="transport-decision"><h2>{text(p["heading"],lang)}</h2>{blocks(p,lang)}'
                      + nav(p,lang) + "<ul>" + guide_links + "</ul></section>")
        if parking:
            html[lang] += render_section(parking_section, parking_sources, lang, day, pages_source)
    family={"id":p["id"], "intent":"choose-car-or-public-transport-antibes-stay",
            "template":"travel","parent":"/about.html","locales":p["locales"],
            "travel_pages_source":bool(parking and pages_source), "choice_table":bool(parking),
            "approval":{"content_reviewed":True,"index_release":False}}
    modules={}
    for item in config["modules"]:
        if item["owner"] not in owners:
            continue
        for lang in LOCALES:
            route=owners[item["owner"]]["locales"][lang]["route"]
            check(route not in modules,"Duplicate transport module")
            d=p["locales"][lang]
            modules[route]=(f'<section class="transport-resolution"><h2>{text(item["heading"],lang)}</h2>'
                            + blocks(item,lang) + leg_list(item["legs"],lang) + nav(item,lang)
                            + f'<p>{anchor(d["route"],d["title"])}</p></section>')
    return [(family,html)],modules,report
