"""Existing cultural owners receive independent, date-scoped admissions decisions."""
from pipeline import check
from routes import LOCALES
from travel_guides import read_sources, render_section, claim_window
from festive import localized

OWNERS={"five-day-cultural-stay","picasso-museum-antibes","nice-cimiez-museums"}

def inject(config, selected, day, *, pages_source):
    check(set(config)=={"version","sources","modules"} and config["version"]==1,
          "Unknown museum admission schema")
    modules=config["modules"]
    check(len(modules)==len(OWNERS) and {x["owner"] for x in modules}==OWNERS,
          "Museum admission must modify only three existing owners")
    sources=read_sources(config["sources"])
    active={family["id"]:family for family,_ in selected}
    additions,report={},{}
    for module in modules:
        check(set(module) in ({"owner","title","claims"}, {"owner","title","claims","calendar"}) and module["claims"],
              "Invalid museum admission record")
        owner=module["owner"]
        for claim in module["claims"]:
            check(claim["source"] in sources, "Unknown museum admission source")
            check(set(claim)=={"source","text","fallback"} or
                  set(claim)=={"source","text","fallback","through"},
                  "Museum admission claims require explicit fallbacks")
        calendar=module.get("calendar")
        if calendar is not None:
            check(owner=="five-day-cultural-stay" and set(calendar)=={"title","columns","claims"}
                  and len(calendar["columns"])==2 and 2<=len(calendar["claims"])<=7,
                  "Calendar table requires a bounded existing cultural itinerary")
            localized(calendar["title"])
            for column in calendar["columns"]:
                localized(column)
            labels={locale:set() for locale in LOCALES}
            for claim in calendar["claims"]:
                check(set(claim)=={"source","label","text","fallback"} and claim["source"] in sources,
                      "Calendar row needs a source, distinct label and fallback")
                label=localized(claim["label"])
                check(all(label[locale] not in labels[locale] for locale in LOCALES), "Duplicate calendar visit")
                for locale in LOCALES:
                    labels[locale].add(label[locale])
        if owner not in active:
            continue
        family=active[owner]
        check(family["template"]=="travel", "Museum module requires an existing travel owner")
        if pages_source:
            family["travel_pages_source"]=True
        if calendar is not None:
            family["choice_table"]=True
        claims=module["claims"]+(calendar["claims"] if calendar is not None else [])
        report[owner]={"current_claims":sum(claim_window(c,sources[c["source"]]).current(day)
                                             for c in claims)}
        for locale in LOCALES:
            route=family["locales"][locale]["route"]
            check(route not in additions, "Duplicate museum admission route")
            additions[route]=(render_section(calendar,sources,locale,day,pages_source)
                              if calendar is not None else "")+render_section(module,sources,locale,day,pages_source)
    return additions,report
