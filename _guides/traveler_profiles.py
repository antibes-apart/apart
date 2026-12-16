"""Small reusable stay plans: one decision, one default, an explicit switch."""
from html import escape

from festive import localized
from pipeline import check

CONSTRAINTS = {"nap-window", "no-admission"}


def profile_section(profile, lang, render_evidence):
    check(set(profile) == {"constraint", "default", "switch", "evidence"}
          and profile["constraint"] in CONSTRAINTS, "Unknown traveler constraint")
    default, switch = (localized(profile[field]) for field in ("default", "switch"))
    check(all(default[locale] != switch[locale] for locale in default), "Traveler needs a different fallback")
    evidence = profile["evidence"]
    check(isinstance(evidence, list) and len({row["source"] for row in evidence}) >= 2,
          "Traveler plan needs two distinct evidence records")
    heading = "Un plan simple et son alternative" if lang == "fr" else "A simple plan and when to switch"
    return (f'<section class="travel-profile"><h2>{heading}</h2><p>{escape(default[lang])}</p>'
            f'<p>{escape(switch[lang])}</p>{"".join(render_evidence(row) for row in evidence)}</section>')
