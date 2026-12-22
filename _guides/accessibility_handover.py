"""Existing transport owners receive scoped date-reviewed assistance handovers."""
from pipeline import check
from routes import LOCALES
from travel_guides import read_sources, render_section, claim_window

OWNERS={"nice-airport-antibes-train","riviera-ter-day-trips","antibes-car-free"}

def inject(config, selected, day, *, pages_source):
    check(set(config)=={"version","sources","modules"} and config["version"]==1,
          "Unknown accessibility handover schema")
    modules=config["modules"]
    check(len(modules)==len(OWNERS) and {x["owner"] for x in modules}==OWNERS,
          "Accessibility handover must modify only three existing owners")
    sources=read_sources(config["sources"])
    active={family["id"]:family for family,_ in selected}
    additions,report={},{}
    for module in modules:
        check(set(module)=={"owner","title","claims"} and module["claims"],
              "Invalid accessibility handover record")
        owner=module["owner"]
        for claim in module["claims"]:
            check(claim["source"] in sources, "Unknown accessibility handover source")
            check(set(claim)=={"source","text","fallback"} or
                  set(claim)=={"source","text","fallback","through"},
                  "Accessibility handover claims require explicit fallbacks")
        if owner not in active:
            continue
        family=active[owner]
        check(family["template"]=="route-guide", "Accessibility module requires an existing route owner")
        if pages_source:
            family["travel_pages_source"]=True
        report[owner]={"current_claims":sum(claim_window(c,sources[c["source"]]).current(day)
                                             for c in module["claims"])}
        for locale in LOCALES:
            route=family["locales"][locale]["route"]
            check(route not in additions, "Duplicate accessibility handover route")
            additions[route]=render_section(module,sources,locale,day,pages_source)
    return additions,report
