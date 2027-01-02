"""Edition evidence is assessed in reports; stable visit decisions have no dated claims."""
from html import escape
from urllib.parse import urlsplit
from pipeline import check, parse_date
from routes import ID, LOCALES
from cannes_events import enquiry_link
from stay_decisions import anchor, text, SUPPORT

HOSTS={"www.mipim.com","en.palaisdesfestivals.com","www.palaisdesfestivals.com",
       "www.canneslions.com","jazzajuan.com","www.voilesdantibes.com","www.antibesartfair.com",
       "www.festivaldesjeux-cannes.com","cannes.com","www.cannes.com","canneseries.com","www.ter.sncf.com"}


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
            renewal=row.get("renewal")
            if renewal:
                check(set(renewal)=={"reviewed_on","review_until","window"}, "Invalid observation renewal")
                new_start,new_end=map(parse_date,(renewal["reviewed_on"],renewal["review_until"]))
                new_first,new_last=map(parse_date,renewal["window"])
                check(start < new_start <= new_end < new_first <= new_last and
                      (new_end-new_start).days <= 30 and new_first.year==new_last.year==event["year"],
                      "Invalid renewed observation window")
                if as_of>=new_start:
                    start,end,first,last=new_start,new_end,new_first,new_last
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


def generate(config, selected, as_of, *, pages_source=False):
    check(set(config) in ({"version","editions","links","pages","modules"},
                          {"version","editions","links","pages","modules","publication_reviews"}) and config["version"]==1,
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

    reviews=config.get("publication_reviews",{})
    check(set(reviews)<=config["editions"].keys(), "Unknown publication review")
    def review_note(event_id, owner, lang):
        review=reviews.get(event_id)
        if not review: return ""
        required={"owner","reviewed_on","review_until","sources","note"}
        check(set(review) in (required,required|{"scope"}) and review["owner"]==owner,
              "Invalid reviewed event owner")
        scope=review.get("scope","consensus")
        check(scope in {"consensus","organizer-and-venue"}, "Unknown publication scope")
        first,last=map(parse_date,(review["reviewed_on"],review["review_until"]))
        check(first<=last and (last-first).days<=30, "Invalid publication review window")
        observations={o["url"]:o for o in config["editions"][event_id]["observations"]}
        urls=review["sources"]
        check(len(urls)>=2 and len(set(urls))==len(urls) and set(urls)<=observations.keys()
              and len({observations[u]["issuer"] for u in urls})>=2, "Uncorroborated publication")
        state=editions(config,first)[event_id]
        if scope=="consensus":
            check(state["status"]=="corroborated", "Conflicting publication evidence")
        else:
            check(len(urls)==2 and all(observations[u]["state"]=="announced" for u in urls),
                  "Missing scoped organizer and venue evidence")
        for u in urls:
            o=observations[u]; win=o.get("renewal",o)
            check(parse_date(win["reviewed_on"])<=first and parse_date(win["review_until"])>=last,
                  "Publication exceeds source review")
        if scope=="consensus":
            start,end=state["window"]
            spans=[(start,end)]
        else:
            spans=[(observations[u].get("renewal",{}).get("window") or observations[u]["window"]) for u in urls]
        check(all(last < parse_date(span[0]) for span in spans), "Publication review overlaps event")
        note=text(review["note"],lang)
        heading="Dates and access" if lang=="en" else "Dates et accès"
        fallback="Recheck the edition with the organiser." if lang=="en" else "Revérifiez l’édition auprès de l’organisateur."
        links=" · ".join(anchor(u,observations[u]["issuer"]) for u in urls)
        def block(active):
            dates="".join(
                f'<p>{escape(observations[urls[i]]["issuer"])+": " if scope=="organizer-and-venue" else ""}'
                f'<time datetime="{start}">{start}</time> – <time datetime="{end}">{end}</time></p>'
                for i,(start,end) in enumerate(spans))
            if active:
                from pipeline import parse_date
                suggested=enquiry_link(parse_date(spans[0][0]),parse_date(spans[0][1]),lang)
                body=dates+f'<p>{note}</p>'+suggested
            else:
                body=f'<p>{fallback}</p>' 
            return f'<section class="event-edition-review"><h2>{heading}</h2>{body}<p>{links}</p></section>'
        if pages_source:
            return ("{% assign event_review_day = site.time | date: '%Y%m%d' | plus: 0 %}"
                    f"{{% if event_review_day >= {first:%Y%m%d} and event_review_day <= {last:%Y%m%d} %}}"
                    +block(True)+"{% else %}"+block(False)+"{% endif %}")
        return block(first<=as_of<=last)

    for p in config["pages"]:
        key=p["id"]
        check(ID.fullmatch(key) and key not in owners and len(p["choices"])>=2 and len(p["events"])==1,"Invalid event stay owner")
        # Never newly claim a named event accessible during a currently known cancellation.
        if set(p["guides"])-owners.keys() or any(states[k]["status"]=="cancelled" for k in p["events"]):
            continue
        event_id=p["events"][0]
        copy={lang:review_note(event_id,key,lang)+content(p,lang,"event-stay-decision") for lang in LOCALES}
        family={"id":key,"intent":f"{key}-event-visitor-stay","template":"travel","parent":"/about.html",
                "locales":p["locales"],"approval":{"content_reviewed":True,"index_release":False}}
        if pages_source and event_id in reviews:
            family["event_review_pages_source"]=True
        owners[key]=family
        pages.append((family,copy))
    for module in config["modules"]:
        if module["owner"] not in owners:
            continue
        for lang in LOCALES:
            route=owners[module["owner"]]["locales"][lang]["route"]
            check(route not in details,"Duplicate event stay module")
            details[route]=content(module,lang,"event-stay-planning")
            for event_id in module["events"]:
                if event_id in reviews:
                    details[route]=review_note(event_id,module["owner"],lang)+details[route]
    return pages,details,states
