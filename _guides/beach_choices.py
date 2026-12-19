"""Small sourced beach decision set; no current sea state, safety or amenity guarantee."""
from html import escape
from urllib.parse import urlsplit
from pipeline import check, parse_date
from routes import ID, LOCALES
from stay_decisions import anchor, text, SUPPORT

HOSTS={"www.antibes-juanlespins.com","www.antibesjuanlespins.com","deliberations.antibes-juanlespins.com"}
ATTRS={"surface","facilities","supervision","access"}
SURFACES={"sand","pebbles"}
LABELS={
 "en":{"sand":"Sand","pebbles":"Pebbles","planned":"Decide before you pack","facilities":"Listed facilities",
       "supervision":"Separate supervision lookup","access":"Access reference","unknown":"Not confirmed; check the municipality."},
 "fr":{"sand":"Sable","pebbles":"Galets","planned":"Choisir avant de préparer ses affaires","facilities":"Équipements recensés",
       "supervision":"Surveillance à vérifier séparément","access":"Informations d’accès","unknown":"Non confirmé ; consultez la commune."}
}


def generate(config, selected, as_of):
    check(set(config)=={"version","sources","beaches","page","modules"} and config["version"]==1,
          "Unknown beach-choice schema")
    owners={family["id"]:family for family,_ in selected}
    report={}
    for key,s in config["sources"].items():
        first,last=map(parse_date,(s["reviewed_on"],s["review_until"]))
        u=urlsplit(s["url"])
        check(ID.fullmatch(key) and 0 <= (last-first).days <= 30 and u.scheme=="https" and u.netloc in HOSTS
              and s["issuer"] and s["claim"] and s["fallback"],"Unverified beach source record")
        report[key]={"current":first<=as_of<=last,"review_until":s["review_until"],"dated_public_claim":False}
    surfaces=set()
    for b in config["beaches"]:
        check(set(b["facts"])==ATTRS and b["facts"]["surface"] and b["facts"]["surface"]["value"] in SURFACES,
              "Beach must distinguish facts and unknowns")
        surfaces.add(b["facts"]["surface"]["value"])
        for attr,fact in b["facts"].items():
            if fact is None:
                check(attr!="surface","Unknown beach surface cannot be grouped")
            else:
                check(set(fact)=={"value","source"} and fact["source"] in report,
                      "Fact needs a registered source without invented times")
    check(surfaces==SURFACES,"Comparison needs both beach surfaces")
    p=config["page"]
    check(ID.fullmatch(p["id"]) and p["id"] not in owners,"Duplicate beach choice")
    if set(p["guides"])-owners.keys():
        return [],{},report

    def source(key,lang):
        s=config["sources"][key]
        return anchor(s["url"],s["label"][lang])

    def links(x,lang):
        planner,planner_label,inquiry,inquiry_label=SUPPORT[lang]
        cols=[source(k,lang) for k in x.get("sources",[])]
        cols.extend(anchor(owners[k]["locales"][lang]["route"], owners[k]["locales"][lang]["title"])
                    for k in x.get("guides",[]) if k in owners)
        cols.extend([anchor(planner,planner_label),anchor(inquiry,inquiry_label)])
        return "<ul>"+"".join(f"<li>{a}</li>" for a in cols)+"</ul>"

    html={}
    for lang in LOCALES:
        t=LABELS[lang]
        panels=[]
        for surface in ("sand","pebbles"):
            items=[]
            for b in config["beaches"]:
                facts=b["facts"]
                if facts["surface"]["value"]!=surface:continue
                lines=[]
                for name in ("facilities","supervision","access"):
                    fact=facts[name]
                    detail=(text(fact["value"],lang)+" · "+source(fact["source"],lang)) if fact else t["unknown"]
                    lines.append(f'<li><strong>{t[name]}:</strong> {detail}</li>')
                items.append(f'<article><h3>{escape(b["name"])}</h3><p>{text(b["choice"],lang)} · '
                             f'{source(facts["surface"]["source"],lang)}</p><ul>'+"".join(lines)+"</ul></article>")
            panels.append(f'<details class="beach-surface" open><summary>{t[surface]}</summary>'+"".join(items)+"</details>")
        html[lang]=(f'<section class="beach-decision"><h2>{t["planned"]}</h2><p>{text(p["decision"],lang)}</p>'
                    +"".join(panels)+links(p,lang)+"</section>")
    owner={"id":p["id"],"intent":"antibes-beach-sand-or-pebbles-visit-choice","template":"travel","parent":"/about.html",
           "locales":p["locales"],"approval":{"content_reviewed":True,"index_release":False}}
    owners[p["id"]]=owner
    modules={}
    for m in config["modules"]:
        if m["owner"] not in owners:continue
        for lang in LOCALES:
            route=owners[m["owner"]]["locales"][lang]["route"]
            check(route not in modules,"Duplicate beach planning module")
            target=p["locales"][lang]
            modules[route]=(f'<section class="beach-planning"><h2>{text(m["heading"],lang)}</h2><p>{text(m["body"],lang)}</p>'
                            +links(m,lang)+f'<p>{anchor(target["route"],target["title"])}</p></section>')
    return [(owner,html)],modules,report
