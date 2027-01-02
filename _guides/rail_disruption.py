"""Source-bounded disruption guidance for the existing airport rail owner."""
from pipeline import check
from routes import LOCALES
from travel_guides import read_sources, render_section

OWNER = "nice-airport-antibes-train"


def inject(config, selected, day, *, pages_source):
    check(set(config) == {"version", "owner", "sources", "title", "claims"}
          and config["version"] == 1 and config["owner"] == OWNER, "Invalid rail notice")
    sources = read_sources(config["sources"])
    check(all(set(c) == {"source", "text", "fallback"} and c["source"] in sources
              for c in config["claims"]), "Rail notice needs a source and fallback")
    matches = [family for family, _ in selected if family["id"] == OWNER]
    if not matches:
        return {}
    family, = matches
    check(family["template"] == "route-guide", "Rail notice requires an existing route owner")
    if pages_source:
        family["travel_pages_source"] = True
    return {family["locales"][lang]["route"]: "\n" + render_section(config, sources, lang, day, pages_source)
            for lang in LOCALES}
