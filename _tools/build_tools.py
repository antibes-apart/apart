"""Build the holiday tools for noindex review or an explicit static release."""
import argparse
from datetime import timedelta
from html import escape
import json
import re
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "_guides"))
from build import GUIDE_START, ORIGIN, SITE, base_files, eligible_data, href_for, shell, site_manifest, validate_manifest
from routes import LOCALES, read_routes, read_sources, render_route_card, route_evidence_blockers
from pipeline import parse_date

PATHS = {
    "en": {"plan": "/tools/itinerary.html", "budget": "/tools/holiday-budget.html"},
    "fr": {"plan": "/fr/outils/itineraire.html", "budget": "/fr/outils/budget-vacances.html"},
}
CARDS = ("old-town-gravette", "ponteil-salis", "cannes-waterfront")
TOOLS_START = b"<!-- generated travel tools:start -->"
TOOLS_END = b"<!-- generated travel tools:end -->"
COSTS = ("lodging", "transport", "activities", "meals", "extras")


def inputs(as_of):
    manifest = site_manifest()
    sources = read_sources(manifest["route_sources"])
    data = eligible_data(as_of)
    cards, pages, expiries = {}, {}, []
    for family in validate_manifest(manifest):
        if family["approval"]["index_release"]:
            pages[family["id"]] = family["locales"]
        if family["template"] != "route-guide":
            continue
        records = read_routes(family, sources)
        for record in records:
            if record.id in CARDS and family["approval"]["index_release"] and not route_evidence_blockers([record], data):
                cards[record.id] = record
                expiries.extend(parse_date(source.reviewed_on) + timedelta(days=120) for source in record.sources)
    available = set(cards) == set(CARDS)
    return (cards if available else {}), pages, min(expiries).isoformat() if available else ""


def guide_links(pages, locale):
    return "\n".join(f'<li><a href="{page[locale]["route"]}">{escape(page[locale]["title"])}</a></li>'
                     for page in pages.values())


def select(label, key, choices):
    options = "".join(f'<option value="{value}">{escape(name)}</option>' for value, name in choices)
    return f'<label>{escape(label)}<select id="{key}">{options}</select></label>'


def planner(t, locale, cards, expires):
    if not cards:
        return f'<p role="status">{t["unavailable"]}</p>'
    markup = []
    for key in CARDS:
        markup.append(render_route_card(cards[key], locale).replace("<li>", f'<li id="{key}" tabindex="-1">', 1))
    starters = "".join(
        f'<li>{escape(label)} <a href="#{key}">{escape(cards[key].locales[locale]["title"])}</a></li>'
        for label, key in zip(t["starters"], CARDS)
    )
    return f"""
<p id="customize-jump" hidden><a href="#controls">{t["customize"]}</a></p>
<section id="starter" class="tool-sheet" data-review-until="{expires}">
<h2>{t["starter"]}</h2>
<ol>{starters}</ol>
<p>{t["snapshot"]} <time datetime="{expires}">{expires}</time>. {t["confirm"]}</p>
<ul class="route-library">{"".join(markup)}</ul>
</section>
<fieldset hidden id="controls" tabindex="-1">
<legend>{t["customize"]}</legend>
{select(t["days"], "days", [(i, str(i)) for i in (1, 2, 3)])}
{select(t["pace"], "pace", list(t["paces"].items()))}
{select(t["party"], "party", list(t["parties"].items()))}
<label>{t["date"]}<input id="first-day" aria-describedby="date-help" autocomplete="off" type="date" min="2000-01-01" max="2099-12-29"></label>
<p id="date-help">{t["date_help"]}</p>
<p id="first-day-error" class="field-error" hidden></p>
<button id="calculate" type="button">{t["run_plan"]}</button>
</fieldset>"""


def budget(t):
    rows = "".join(f'<li><label><span>{escape(t["costs"][key])}</span>'
                   f'<input inputmode="decimal" maxlength="12" type="text" id="{key}" '
                   f'aria-describedby="budget-help {key}-error" autocomplete="off" disabled></label>'
                   f'<p class="field-error" id="{key}-error" hidden></p></li>' for key in COSTS)
    return f"""
<section class="tool-sheet">
<h2>{t["worksheet"]}</h2>
<p id="budget-help">{t["budget_help"]}</p>
<ul class="costs">{rows}</ul>
<div hidden id="controls"><button id="calculate" type="button">{t["run_budget"]}</button>
</div>
</section>"""


def render(kind, locale, t, cards, pages, expires, *, release):
    styles, menu, navbar, dock, cta = shell(locale)
    other = "fr" if locale == "en" else "en"
    sibling = "budget" if kind == "plan" else "plan"
    local = t[locale]
    options = planner(local, locale, cards, expires) if kind == "plan" else budget(local)
    fallback = f'<p id="tool-fallback">{local[kind + "_fallback"]}</p>' if kind == "budget" or cards else ""
    config = json.dumps({"version": 1, "tool": kind, "locale": locale, "copy": local,
                         "costs": COSTS, "routes": list(cards)},
                        ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if release:
        seo = "\n".join([
            f'<link rel="canonical" href="{ORIGIN}{PATHS[locale][kind]}">',
            *(f'<link rel="alternate" hreflang="{lang}" href="{ORIGIN}{PATHS[lang][kind]}">' for lang in LOCALES),
        ])
    else:
        seo = '<meta name="robots" content="noindex,follow">'
    return f"""<!doctype html>
<html lang="{locale}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{seo}
<meta name="description" content="{escape(local[kind + "_intro"])}">
<meta name="referrer" content="no-referrer">
<title>{local[kind]} | Apart Antibes</title>
{styles}
<link rel="stylesheet" href="/tools/holiday-tools.css">
</head>
<body class="with-contact-dock">
<div class="contact-dock-page" tabindex="0" role="region" aria-label="{local["page"]}">
<a class="tool-skip" href="#tool-content">{local["skip"]}</a>
{navbar}
<main class="container tool-main" id="tool-content" tabindex="-1">
<p class="tool-nav"><a href="{href_for("/about.html", locale)}">{local["about"]}</a>
<a href="{PATHS[locale][sibling]}">{local[sibling]}</a>
<a href="{PATHS[other][kind]}" lang="{other}">{local["language"]}</a></p>
<h1>{local[kind]}</h1>
<p class="tool-intro">{local[kind + "_intro"]}</p>
<p class="tool-privacy">{local["privacy"]}</p>
{fallback}
{options}
<p id="tool-status" role="status"></p>
<section class="tool-sheet result" id="result" aria-labelledby="result-title" hidden>
<h2 id="result-title" tabindex="-1">{local["result"]}</h2><div id="output"></div>
<button id="print" type="button">{local["print"]}</button>
</section>
<section class="tool-links"><h2>{local["guides"]}</h2><ul>{guide_links(pages, locale)}</ul>
<p>{cta}</p></section>
</main></div>
<div class="contact-dock">{dock}</div>
<script type="application/json" id="tool-data">{config}</script>
<script src="/{menu}" defer></script>
<script type="module" src="/tools/holiday-tools.js"></script>
</body></html>
"""


def strip_tools_block(source):
    block = re.escape(TOOLS_START) + rb".*?" + re.escape(TOOLS_END) + rb"\r?\n"
    source, removed = re.subn(block, b"", source, flags=re.S)
    if removed > 1 or TOOLS_START in source or TOOLS_END in source:
        raise ValueError("Invalid travel-tools discovery block")
    return source


def generated_tools_block(source, anchor, content):
    source = strip_tools_block(source)
    if source.count(anchor) != 1:
        raise ValueError("Missing travel-tools insertion point")
    newline = b"\r\n" if b"\r\n" in source else b"\n"
    rendered = newline.join([TOOLS_START, content.encode().replace(b"\n", newline), TOOLS_END, b""])
    return source.replace(anchor, rendered + anchor, 1)


def build(output, as_of, *, release=False):
    output = output.resolve()
    if output.exists() or output.is_relative_to(SITE):
        raise ValueError("Choose a new output directory outside the checkout")
    copy = json.loads((ROOT / "copy.json").read_text())
    cards, pages, expires = inputs(as_of)
    if release and not cards:
        raise ValueError("Refresh starter itinerary evidence before releasing the tools")
    with TemporaryDirectory(dir=output.parent) as work:
        target = Path(work) / "site"
        public = [*base_files(), *(path.relative_to(SITE).as_posix()
                  for folder in ("guides", "fr/guides") for path in (SITE / folder).glob("*.html"))]
        for name in public:
            path = target / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SITE / name, path)
        for locale in LOCALES:
            for kind, route in PATHS[locale].items():
                path = target / route[1:]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(render(kind, locale, copy, cards, pages, expires, release=release), encoding="utf-8")
        for source, asset in (("holiday-tools.css", "holiday-tools.css"),
                              ("holiday-tools.js", "holiday-tools.js"), ("model.mjs", "model.js")):
            shutil.copyfile(ROOT / source, target / "tools" / asset)
        # Keep both generators independently reproducible. The tools block comes before the guides block.
        links = "".join(f'<li lang="{locale}"><a href="{path}">{escape(copy[locale][key])}</a></li>'
                        for locale in LOCALES for key, path in PATHS[locale].items())
        for name in ("index.html", "about.html"):
            path = target / name
            source = path.read_bytes()
            nav = f'<nav aria-label="Travel tools" class="container"><ul>{links}</ul></nav>'
            anchor = GUIDE_START if GUIDE_START in source else b"<footer>"
            source = generated_tools_block(source, anchor, nav)
            if not release:
                source = source.replace(b"</head>", b'<meta name="robots" content="noindex,follow">\n</head>', 1)
            path.write_bytes(source)
        sitemap = target / "sitemap.xml"
        source = sitemap.read_bytes()
        routes = sorted(route for paths in PATHS.values() for route in paths.values()) if release else []
        entries = "\n".join(f"   <url><loc>{ORIGIN}{route}</loc></url>" for route in routes)
        if release:
            sitemap.write_bytes(generated_tools_block(source, GUIDE_START, entries))
        else:
            sitemap.write_bytes(strip_tools_block(source))
        target.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=parse_date, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    build(args.output, args.as_of, release=args.release)
