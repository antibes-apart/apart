"""Small sourced beach decision set; no current sea state, safety or amenity guarantee."""
from html import escape
import re
from urllib.parse import urlsplit
from pipeline import check, parse_date
from routes import ID, LOCALES
from stay_decisions import anchor, text, SUPPORT
from beaches import beach_records
from festive import Source
from travel_guides import render_claim

HOSTS={"www.antibes-juanlespins.com","www.antibesjuanlespins.com","deliberations.antibes-juanlespins.com","www.data.gouv.fr","www.envibus.fr","baignades.sante.gouv.fr"}
ATTRS={"surface","facilities","supervision","access"}
SURFACES={"sand","pebbles"}
LABELS={
 "en":{"sand":"Sand","pebbles":"Pebbles","planned":"Decide before you pack","facilities":"Listed facilities",
       "supervision":"Separate supervision lookup","access":"Access reference","unknown":"Not confirmed; check the municipality."},
 "fr":{"sand":"Sable","pebbles":"Galets","planned":"Choisir avant de préparer ses affaires","facilities":"Équipements recensés",
       "supervision":"Surveillance à vérifier séparément","access":"Informations d’accès","unknown":"Non confirmé ; consultez la commune."}
}


def generate(config, selected, as_of, *, projection=None, pages_source=False):
    check(set(config)=={"version","sources","beaches","page","modules"} and config["version"]==1,
          "Unknown beach-choice schema")
    owners={family["id"]:family for family,_ in selected}
    report={}
    live_sources={}
    inventory = {row["fields"]["name.fr"].upper(): row["fields"]
                 for row in beach_records(projection)} if projection is not None else {}
    for key,s in config["sources"].items():
        first,last=map(parse_date,(s["reviewed_on"],s["review_until"]))
        u=urlsplit(s["url"])
        check(ID.fullmatch(key) and 0 <= (last-first).days <= 30 and u.scheme=="https" and u.netloc in HOSTS
              and s["issuer"] and s["claim"] and s["fallback"],"Unverified beach source record")
        report[key]={"current":first<=as_of<=last,"review_until":s["review_until"],"dated_public_claim":False}
        live_sources[key]=Source(s["url"],s["issuer"],first,last)
    surfaces=set()
    for b in config["beaches"]:
        check(set(b["facts"])==ATTRS and b["facts"]["surface"] and b["facts"]["surface"]["value"] in SURFACES,
              "Beach must distinguish facts and unknowns")
        surfaces.add(b["facts"]["surface"]["value"])
        if "choice_source" in b:
            check(b["choice_source"] in report,"Unknown choice source")
        for attr,fact in b["facts"].items():
            if fact is None:
                check(attr!="surface","Unknown beach surface cannot be grouped")
            else:
                check(fact.get("source") in report, "Fact needs a registered source without invented times")
                if "rows" in fact:
                    check(attr=="facilities" and set(fact)=={"rows","source"} and fact["source"]=="facility-register",
                          "Facility inventory rows require the verified dataset")
                    rows=fact["rows"]
                    check(isinstance(rows,list) and rows and len(set(rows))==len(rows)
                          and all(row in inventory and re.search(r" "+re.escape(b["name"].upper())+r"(?: [0-9]+)?$",row) for row in rows),
                          "Unreviewed or mismatched public beach rows")
                elif "fallback" in fact:
                    check(attr in {"supervision","access"} and set(fact)=={"value","source","fallback"}
                          and set(fact["fallback"])==set(LOCALES)
                          and fact["value"]!=fact["fallback"],"Dated beach claim requires independent safe fallback")
                    report[fact["source"]]["dated_public_claim"]=True
                else:
                    check(set(fact)=={"value","source"},"Unknown beach fact schema")
    check(surfaces==SURFACES,"Comparison needs both beach surfaces")
    p=config["page"]
    check(ID.fullmatch(p["id"]) and p["id"] not in owners,"Duplicate beach choice")
    if set(p["guides"])-owners.keys():
        return [],{},report

    def source(key,lang):
        s=config["sources"][key]
        return anchor(s["url"],s["label"][lang])

    def facilities(fact, lang):
        # Rows are the already-reviewed public worksheet projection. Keep Salis
        # sections separate; never add counts or fill an unreported field.
        items=[]
        for row in fact["rows"]:
            fields=inventory[row]
            showers=fields.get("shower_count")
            toilet=fields.get("toilet_type")
            access=fields.get("access_listed")
            if lang=="fr":
                parts=[f"Douches recensées : {showers}" if showers is not None else "Douches : non renseigné",
                       {"listed":"WC recensés (type non précisé)","chemical":"WC chimiques","absent":"WC absents selon la source"}.get(toilet,"WC : non renseigné"),
                       "Accessibilité indiquée" if access is True else ("Accessibilité non indiquée" if access is False else "Accessibilité : non renseigné")]
            else:
                parts=[f"Showers listed: {showers}" if showers is not None else "Showers: unreported",
                       {"listed":"Toilets listed (type unspecified)","chemical":"Chemical toilet listed","absent":"Toilets absent per source"}.get(toilet,"Toilets: unreported"),
                       "Accessibility indicated" if access is True else ("Accessibility not indicated" if access is False else "Accessibility: unreported")]
            items.append("<li><strong>"+escape(row)+"</strong> · "+escape("; ".join(parts))+"</li>")
        heading=("Inventaire municipal du 29 juillet 2026 ; disponibilité actuelle à vérifier."
                 if lang=="fr" else "Municipal inventory of 29 July 2026; check current provision separately.")
        return "<p>"+escape(heading)+"</p><ul>"+"".join(items)+"</ul><p>"+source(fact["source"],lang)+"</p>"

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
                    if fact and "rows" in fact:
                        detail=facilities(fact,lang)
                    elif fact and "fallback" in fact:
                        detail=render_claim({"source":fact["source"],"text":fact["value"],"fallback":fact["fallback"]},
                                            live_sources,lang,as_of,pages_source)
                    else:
                        detail=(text(fact["value"],lang)+" · "+source(fact["source"],lang)) if fact else t["unknown"]
                    lines.append(f'<tr><th scope="row">{t[name]}</th><td>{detail}</td></tr>')
                choice_sources=[source(facts["surface"]["source"],lang)]
                if b.get("choice_source"):
                    choice_sources.append(source(b["choice_source"],lang))
                cols=("Critère","Source et vérification") if lang=="fr" else ("Check","Record and next check")
                items.append(f'<article><h3>{escape(b["name"])}</h3><p>{text(b["choice"],lang)} · '
                             +" · ".join(choice_sources)+"</p>"
                             f'<table class="travel-choices" aria-label="{escape(b["name"])}"><thead><tr>'
                             f'<th scope="col">{cols[0]}</th><th scope="col">{cols[1]}</th></tr></thead><tbody>'
                             +"".join(lines)+"</tbody></table></article>")
            panels.append(f'<details class="beach-surface" open><summary>{t[surface]}</summary>'+"".join(items)+"</details>")
        html[lang]=(f'<section class="beach-decision"><h2>{t["planned"]}</h2><p>{text(p["decision"],lang)}</p>'
                    +"".join(panels)+links(p,lang)+"</section>")
    owner={"id":p["id"],"intent":"antibes-beach-sand-or-pebbles-visit-choice","template":"travel","parent":"/about.html",
           "locales":p["locales"],"travel_pages_source":pages_source,"choice_table":True,
           "approval":{"content_reviewed":True,"index_release":False}}
    owners[p["id"]]=owner
    modules={}
    for m in config["modules"]:
        if m["owner"] not in owners:continue
        decision=m.get("dated_decision")
        if decision:
            check(set(decision)=={"heading","claims"} and decision["claims"],"Missing dated beach decision evidence")
            for claim in decision["claims"]:
                check(set(claim)=={"source","text","fallback"} and claim["source"] in report,
                      "Dated beach decision needs a registered source and explicit fallback")
                report[claim["source"]]["dated_public_claim"]=True
            if pages_source:
                owners[m["owner"]]["travel_pages_source"]=True
        for lang in LOCALES:
            route=owners[m["owner"]]["locales"][lang]["route"]
            check(route not in modules,"Duplicate beach planning module")
            target=p["locales"][lang]
            extra=""
            if decision:
                extra=(f'<div class="beach-supervision"><h3>{text(decision["heading"],lang)}</h3>'
                       +"".join(render_claim(c,live_sources,lang,as_of,pages_source) for c in decision["claims"])
                       +"</div>")
            modules[route]=(f'<section class="beach-planning"><h2>{text(m["heading"],lang)}</h2><p>{text(m["body"],lang)}</p>'
                            +extra+links(m,lang)+f'<p>{anchor(target["route"],target["title"])}</p></section>')
    return [(owner,html)],modules,report
