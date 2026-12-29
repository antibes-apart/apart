"""One destination owner per verifiable decision, with separate last-mile fallback."""
from urllib.parse import urlsplit
from pipeline import check, parse_date
from routes import ID, LOCALES
from stay_decisions import anchor, text, SUPPORT
from festive import Source
from travel_guides import render_section

HOSTS={"www.saint-raphael.com","www.esterel-cotedazur.com","www.ter.sncf.com","www.var.gouv.fr",
       "www.ville-valbonne.fr","www.envibus.fr","www.menton-riviera-merveilles.fr","www.villa-ephrussi.com",
       "www.mnhn.fr","www.antibes-juanlespins.com"}


def generate(config, selected, as_of, *, pages_source=False):
    check(set(config)=={"version","sources","destinations","modules"} and config["version"]==1,
          "Unknown destination-choice schema")
    owners={family["id"]:family for family,_ in selected}
    report={}
    dated_sources={}
    for key,s in config["sources"].items():
        first,last=map(parse_date,(s["reviewed_on"],s["review_until"]))
        u=urlsplit(s["url"])
        check(ID.fullmatch(key) and 0 <= (last-first).days <= 30 and u.scheme=="https" and u.netloc in HOSTS
              and s["issuer"] and s["claim"] and s["fallback"],"Unverified destination source record")
        report[key]={"current":first<=as_of<=last,"review_until":s["review_until"],"dated_public_claim":False}
        dated_sources[key]=Source(s["url"],s["issuer"],first,last)

    def links(x,lang):
        planner,planner_label,inquiry,inquiry_label=SUPPORT[lang]
        cols=[anchor(config["sources"][k]["url"],config["sources"][k]["label"][lang]) for k in x.get("sources",[])]
        cols.extend(anchor(owners[k]["locales"][lang]["route"], owners[k]["locales"][lang]["title"])
                    for k in x.get("guides",[]) if k in owners)
        cols.extend([anchor(planner,planner_label),anchor(inquiry,inquiry_label)])
        return "<ul>"+"".join(f"<li>{a}</li>" for a in cols)+"</ul>"

    pages=[]
    used=set()
    for p in config["destinations"]:
        key=p["id"]
        check(ID.fullmatch(key) and key not in owners and key not in used
              and set(p["sources"]) <= report.keys() and p["transport_source"] in p["sources"]
              and p["place_source"] in p["sources"] and p["transport_source"]!=p["place_source"],
              "Destination must use distinct place and transport sources")
        used.add(key)
        check(set(p["decision"])=={"place","last_mile","fallback"} and len(p["guides"])>=2,
              "Separate destination, last mile and fallback required")
        if set(p["guides"])-owners.keys():continue
        family={"id":key,"intent":f"{key}-destination-visit-and-last-mile","template":"travel","parent":"/about.html",
                "locales":p["locales"],"approval":{"content_reviewed":True,"index_release":False}}
        notice=p.get("dated_notice")
        if notice:
            check(key=="cap-dramont-coastal-choice" and set(notice)=={"title","claims"} and notice["claims"]
                  and all(set(c)=={"source","text","fallback"} and c["source"] in p["sources"] for c in notice["claims"]),
                  "Dated route notice requires an explicit approved destination and reviewed source")
            for claim in notice["claims"]:
                report[claim["source"]]["dated_public_claim"]=True
            if pages_source:
                family["travel_pages_source"]=True
        owners[key]=family
        copy={}
        for lang in LOCALES:
            headings=("Destination first","Check the final leg","If the outing does not fit") if lang=="en" else (
                "Choisir d’abord la visite","Vérifier le dernier trajet","Si la sortie ne convient pas")
            parts="".join(f"<h3>{label}</h3><p>{text(p['decision'][field],lang)}</p>"
                          for field,label in zip(("place","last_mile","fallback"),headings))
            copy[lang]=f'<section class="destination-choice"><h2>{text(p["heading"],lang)}</h2>{parts}'+links(p,lang)+"</section>"
            if notice:
                copy[lang]+=render_section(notice,dated_sources,lang,as_of,pages_source)
        pages.append((family,copy))
    blocks={}
    for m in config["modules"]:
        if m["owner"] not in owners or set(m["requires"])-owners.keys():continue
        check(set(m["sources"])<=report.keys() and set(m["requires"])<=set(m["guides"]),"Unverified destination comparison")
        for lang in LOCALES:
            route=owners[m["owner"]]["locales"][lang]["route"]
            check(route not in blocks,"Duplicate destination comparison owner")
            decisions="".join(f"<h3>{text(c['heading'],lang)}</h3><p>{text(c['body'],lang)}</p>" for c in m["choices"])
            blocks[route]=f'<section class="destination-planning"><h2>{text(m["heading"],lang)}</h2>{decisions}'+links(m,lang)+"</section>"
    return pages,blocks,report
