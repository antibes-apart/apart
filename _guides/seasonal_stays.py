"""One fixed annual decision matrix backed by existing month/event/closure owners."""
from urllib.parse import urlsplit
from pipeline import check, parse_date
from routes import ID, LOCALES
from stay_decisions import anchor, text, SUPPORT
from travel_guides import validate_climate

HOSTS={"www.data.gouv.fr","www.ville-grasse.fr","www.antibes-juanlespins.com",
       "www.marathon06.com","jazzajuan.com","meteofrance.com","www.ter.sncf.com"}
SEASONS={
 "spring":(3,4,5),"summer":(6,7,8),"autumn":(9,10,11),"winter":(12,1,2)
}
LABELS={
 "en":{"spring":"Spring · March–May","summer":"Summer · June–August","autumn":"Autumn · September–November","winter":"Winter · December–February"},
 "fr":{"spring":"Printemps · mars à mai","summer":"Été · juin à août","autumn":"Automne · septembre à novembre","winter":"Hiver · décembre à février"}
}

def season_for(month):
    check(type(month) is int and 1<=month<=12,"Invalid month")
    return next(s for s,months in SEASONS.items() if month in months)

def generate(config, climate, selected, as_of):
    check(set(config)=={"version","sources","seasons","page","modules"} and config["version"]==1,
          "Unknown annual decision schema")
    validate_climate(climate)
    check(list(config["seasons"])==list(SEASONS),"Season matrix must cover one year exactly")
    owners={family["id"]:family for family,_ in selected}
    report={}
    for key,s in config["sources"].items():
        first,last=map(parse_date,(s["reviewed_on"],s["review_until"]))
        u=urlsplit(s["url"])
        check(ID.fullmatch(key) and 0 <= (last-first).days <= 30 and u.scheme=="https" and u.netloc in HOSTS
              and s["issuer"] and s["claim"] and s["fallback"],"Unverified annual decision source")
        report[key]={"current":first<=as_of<=last,"review_until":s["review_until"],"dated_public_claim":False}
    p=config["page"]
    check(ID.fullmatch(p["id"]) and p["id"] not in owners,"Duplicate annual decision")
    needed={k for row in config["seasons"].values() for k in row["guides"]}
    if not needed <= owners.keys():return [],{},report
    def source(k,lang):
        s=config["sources"][k]
        return anchor(s["url"],s["label"][lang])
    def guide(k,lang):
        d=owners[k]["locales"][lang]
        return anchor(d["route"],d["title"])
    def li(items):
        return "<ul>"+"".join(f"<li>{x}</li>" for x in items)+"</ul>"
    html={}
    for lang in LOCALES:
        rows=[]
        for key,row in config["seasons"].items():
            check(set(row["sources"])<=report.keys() and len(row["guides"])>=2,"Unverified season choice")
            rows.append(f'<section class="annual-season" id="{key}"><h3>{LABELS[lang][key]}</h3>'
                        f'<p>{text(row["decision"],lang)}</p><p>{text(row["fallback"],lang)}</p>'
                        +li([guide(g,lang) for g in row["guides"]]+[source(k,lang) for k in row["sources"]])+"</section>")
        planner,planner_label,inquiry,inquiry_label=SUPPORT[lang]
        html[lang]=(f'<section class="annual-stay"><h2>{text(p["heading"],lang)}</h2><p>{text(p["climate"],lang)} '
                    + source("climate",lang)+"</p>"
                    +li([anchor("#"+k,LABELS[lang][k]) for k in SEASONS])+"".join(rows)
                    +li([anchor(planner,planner_label),anchor(inquiry,inquiry_label)])+"</section>")
    family={"id":p["id"],"intent":"choose-antibes-stay-season-by-interest","template":"travel","parent":"/about.html",
            "locales":p["locales"],"approval":{"content_reviewed":True,"index_release":False}}
    blocks={}
    for m in config["modules"]:
        if m["owner"] not in owners:continue
        check(m["season"] in SEASONS,"Invalid seasonal decision target")
        for lang in LOCALES:
            route=owners[m["owner"]]["locales"][lang]["route"]
            check(route not in blocks,"Duplicate annual planning surface")
            target=p["locales"][lang]
            label="Compare stay seasons by interest" if lang=="en" else "Comparer les saisons selon votre séjour"
            blocks[route]=(f'<section class="annual-planning"><h2>{label}</h2><p>{text(m["body"],lang)} '
                           +anchor(target["route"]+"#"+m["season"],LABELS[lang][m["season"]])+"</p></section>")
    return [(family,html)],blocks,report
