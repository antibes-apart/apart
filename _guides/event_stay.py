"""Edition evidence is assessed in reports; stable visit decisions have no dated claims."""
from html import escape
from urllib.parse import urlsplit
from pipeline import check, parse_date
from routes import ID, LOCALES
from stay_decisions import anchor, text, SUPPORT

HOSTS={"www.mipim.com","en.palaisdesfestivals.com","www.palaisdesfestivals.com",
       "www.canneslions.com","jazzajuan.com","www.voilesdantibes.com","www.antibesartfair.com",
       "www.festivaldesjeux-cannes.com","cannes.com","canneseries.com","www.ter.sncf.com"}


def editions(config, as_of):
    retained={}
    for key, event in config["editions"].items():
        check(ID.fullmatch(key) and event["year"]==2027 and event["venue"] and event["access"],
              "Invalid edition identity/venue/access")
        verified=[]
        active=[]
        seen=set()
        for row in event["observations"]:
            start,end=map(parse_date,(row["reviewed_on"],row["review_until"]))
            u=urlsplit(row["url"])
            check(u.scheme=="https" and u.netloc in HOSTS and row["issuer"] and row["scope"]
                  and row["url"] not in seen and 0 <= (end-start).days <= 30, "Invalid organizer observation")
            seen.add(row["url"])
            mode=row["state"]
            check(mode in {"announced","unknown","cancelled"}, "Invalid edition status")
            if mode=="announced":
                first,last=map(parse_date,row["window"])
                check(start <= first <= last and first.year==last.year==event["year"]
                      and (last-first).days<=31, "Invalid edition window")
            else:
                check(row["window"] is None, "Undated/cancelled observation must not give a window")
            if start<=as_of<=end:
                active.append(row)
                if mode=="announced" and as_of<=last:
                    verified.append((first.isoformat(),last.isoformat()))
        window=None
        # A recorded cancellation requires explicit re-review; elapsed time cannot reopen an edition.
        if any(row["state"]=="cancelled" for row in event["observations"]):
            status="cancelled"
        elif not active:
            status="stale"
        elif len(set(verified)) > 1:
            status="conflict"
        elif len(verified)>=2 and len({row["issuer"] for row in active if row["state"]=="announced"})>=2:
            status="corroborated"
            window=list(verified[0])
        else:
            status="unconfirmed"
        retained[key]={"status":status,"window":window,"public_dates":False}
    return retained


def generate(config, selected, as_of):
    check(set(config)=={"version","editions","links","pages","modules"} and config["version"]==1,
          "Unknown event-stay schema")
    states=editions(config,as_of)
    owners={family["id"]:family for family,_ in selected}
    pages,details=[],{}
    for key,link in config["links"].items():
        u=urlsplit(link["url"])
        check(ID.fullmatch(key) and u.scheme=="https" and u.netloc in HOSTS and link["label"], "Unknown issuer link")

    def content(x,lang,klass):
        check(set(x["sources"])<=config["links"].keys() and set(x["events"])<=states.keys(),
              "Unproven event reference")
        planner,planner_label,inquiry,inquiry_label=SUPPORT[lang]
        decisions="".join(f"<h3>{text(c['heading'],lang)}</h3><p>{text(c['body'],lang)}</p>" for c in x["choices"])
        links="".join(f'<li>{anchor(config["links"][k]["url"],config["links"][k]["label"])}</li>' for k in x["sources"])
        links+="".join(f'<li>{anchor(owners[k]["locales"][lang]["route"], owners[k]["locales"][lang]["title"])}</li>'
                       for k in x.get("guides",[]) if k in owners)
        return (f'<section class="{klass}"><h2>{text(x["heading"],lang)}</h2>{decisions}<ul>{links}'
                f'<li>{anchor(planner,planner_label)}</li><li>{anchor(inquiry,inquiry_label)}</li></ul></section>')

    for p in config["pages"]:
        key=p["id"]
        check(ID.fullmatch(key) and key not in owners and len(p["choices"])>=2 and len(p["events"])==1,"Invalid event stay owner")
        # Never newly claim a named event accessible during a currently known cancellation.
        if set(p["guides"])-owners.keys() or any(states[k]["status"]=="cancelled" for k in p["events"]):
            continue
        copy={lang:content(p,lang,"event-stay-decision") for lang in LOCALES}
        family={"id":key,"intent":f"{key}-event-visitor-stay","template":"travel","parent":"/about.html",
                "locales":p["locales"],"approval":{"content_reviewed":True,"index_release":False}}
        owners[key]=family
        pages.append((family,copy))
    for module in config["modules"]:
        if module["owner"] not in owners:
            continue
        for lang in LOCALES:
            route=owners[module["owner"]]["locales"][lang]["route"]
            check(route not in details,"Duplicate event stay module")
            details[route]=content(module,lang,"event-stay-planning")
    return pages,details,states
