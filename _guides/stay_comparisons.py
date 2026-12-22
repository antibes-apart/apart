"""Balanced lodging decisions without rankings or commercial scores."""
from html import escape

from festive import localized
from pipeline import check


AXES = ("arrival", "shore", "daily")


def validate_comparison(guide):
    comparison = guide["comparison"]
    check(isinstance(comparison["other"], str) and comparison["other"].strip(), "Missing comparison destination")
    axes = tuple(section.get("axis") for section in guide["sections"])
    check(axes in (AXES, AXES + ("regional",)), "Unexpected comparison axis")
    if axes[-1] == "regional":
        section = guide["sections"][-1]
        check(len(section.get("columns", [])) == 2 and len(section["claims"]) >= 2,
              "Regional comparison must expose distinct scenario choices")
    check(all(len({c["source"] for c in row["claims"]}) >= 2 for row in guide["sections"]),
          "Each comparison axis needs distinct evidence for both places")
    decisions = comparison["decision"]
    check(set(decisions) == {"antibes", "other"}, "Comparison needs distinct reasons to stay on both sides")
    antibes, other = (localized(decisions[k]) for k in ("antibes", "other"))
    check(all(antibes[lang] != other[lang] for lang in antibes), "Comparison is not balanced")


def comparison_section(comparison, lang):
    fr = lang == "fr"
    title = "Quand choisir chaque base" if fr else "When to choose each base"
    note = ("Ce guide est publié par le propriétaire d’un appartement dans le centre d’Antibes. "
            "Il indique aussi quand l’autre destination convient mieux, sans classer les logements."
            if fr else
            "This guide is published by the owner of an apartment in central Antibes. "
            "It also says when the other destination fits better, without ranking accommodation.")
    sides = (("Centre d’Antibes" if fr else "Central Antibes", "antibes"), (comparison["other"], "other"))
    rows = "".join(f"<li><strong>{escape(label)}:</strong> {escape(comparison['decision'][key][lang])}</li>"
                   for label, key in sides)
    return f'<section class="stay-comparison"><h2>{title}</h2><p>{note}</p><ul>{rows}</ul></section>'
