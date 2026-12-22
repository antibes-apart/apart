"""Small, explicit contextual decision links; no ranking or traffic claim."""
from collections import Counter
from html import escape

from pipeline import check
from routes import ID, LOCALES
from semantic_navigation import localized


def render_link(entry, lang, destination):
    return (f'<p class="post-research-link">{escape(entry["before"][lang])}'
            f'<a href="{escape(destination, quote=True)}">{escape(entry["anchor"][lang])}</a>'
            f'{escape(entry["after"][lang])}</p>')


def inject(config, selected, details):
    check(set(config) == {"version", "links"} and config["version"] == 1, "Invalid link schema")
    owners = {family["id"]: (family, content) for family, content in selected}
    additions = {}
    seen = set()
    targets = Counter()
    for entry in config["links"]:
        check(set(entry) == {"source", "target", "anchor", "before", "after"}, "Invalid link record")
        source, target = entry["source"], entry["target"]
        check(ID.fullmatch(source) and ID.fullmatch(target) and source != target and (source, target) not in seen,
              "Invalid or duplicate contextual owner link")
        seen.add((source, target))
        targets[target] += 1
        check(targets[target] <= 3, "Too many new links into a single target")
        for field in ("anchor", "before", "after"):
            values = localized(entry[field])
            check(values["en"] != values["fr"], "Missing translated link copy")
        if source not in owners or target not in owners:
            continue
        family, content = owners[source]
        for lang in LOCALES:
            route = family["locales"][lang]["route"]
            dest = owners[target][0]["locales"][lang]["route"]
            check(route != dest, "Context link cannot target itself")
            existing = (content.get(lang, "") if isinstance(content, dict) else "") + details.get(route, "")
            if f'href="{dest}"' in existing or f'href="{dest}"' in additions.get(route, ""):
                continue
            block = render_link(entry, lang, dest)
            additions[route] = additions.get(route, "") + block
    return additions
