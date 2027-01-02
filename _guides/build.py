"""Build private Apart guide previews or a gated static release from Mission C evidence."""
import argparse
from collections import defaultdict
from html import escape
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as XML

SITE = Path(__file__).resolve().parents[1]
DATA = SITE / "_tourism"
sys.path.insert(0, str(DATA))
from pipeline import check, dump, parse_date, read_json, snapshot  # noqa: E402
from pipeline import entity_id, https, load_sources  # noqa: E402
from beaches import LIMIT, beach_records, verify_workbook  # noqa: E402
import beach_stations  # noqa: E402
import festive  # noqa: E402
import cannes_events  # noqa: E402
import annual_events  # noqa: E402
import winter  # noqa: E402
from routes import read_routes, read_sources, render_routes, route_evidence_blockers  # noqa: E402

ROOT = Path(__file__).resolve().parent
ORIGIN = "https://www.apartantibes.com"
LOCALES = ("en", "fr")
LEGACY_INTENTS = {"/": "find-apartment", "/about.html": "apartment-details",
                  "/contact.html": "contact-and-booking"}
ROUTE = re.compile(r"/(?:fr/)?guides/[a-z0-9]+(?:-[a-z0-9]+)*\.html")
KEY = re.compile(r"[a-z]+(?:-[a-z0-9]+)*")
GUIDE_START = b"<!-- generated guides:start -->"
GUIDE_END = b"<!-- generated guides:end -->"
FACILITIES = {"toilet_type", "shower_count", "access_listed", "access_label"}
COPY = {
    "en": {"home": "Home", "about": "About the apartment", "booking": "Contact & Booking",
           "menu": "Toggle menu", "shortcuts": "Contact shortcuts", "whatsapp": "Message on WhatsApp",
           "facebook": "Visit us on Facebook", "content": "Page content", "language": "Français",
           "planning": "Before your visit", "source": "Source record",
           "updated": "Publisher update", "address": "Listed address", "library": "Libraries",
           "museum": "Museum", "toilet_type": "Toilets", "shower_count": "Showers listed",
           "access_listed": "Accessibility indication", "access_label": "Label indication",
           "present": "Indicated by the source", "listed": "Listed · type not reported",
           "chemical": "Chemical toilet (WC chimique)", "absent": "Recorded as absent", "unknown": "Unreported",
           "sectors": "Choose a sector", "entries": "source entries",
           "licence": "Open Licence 2.0", "preview": "Preview for review", "related": "Plan more of your stay"},
    "fr": {"home": "Accueil", "about": "À propos de l’appartement", "booking": "Contact et réservation",
           "menu": "Ouvrir ou fermer le menu", "shortcuts": "Raccourcis de contact",
           "whatsapp": "Écrire sur WhatsApp", "facebook": "Retrouvez-nous sur Facebook",
           "content": "Contenu de la page", "language": "English", "compare": "Comparer les lieux",
           "planning": "Avant votre visite", "source": "Fiche source", "updated": "Mise à jour par la source",
           "address": "Adresse indiquée", "library": "Médiathèques", "museum": "Musée",
           "toilet_type": "Toilettes", "shower_count": "Douches indiquées",
           "access_listed": "Indication d’accessibilité", "access_label": "Indication de label",
           "present": "Indiqué par la source", "listed": "Indiquées · type non renseigné",
           "chemical": "WC chimique", "absent": "Signalé comme absent", "unknown": "Non renseigné",
           "sectors": "Choisir un secteur", "entries": "fiches source",
           "licence": "Licence Ouverte 2.0", "preview": "Aperçu pour validation", "related": "Préparer la suite du séjour"},
}


def validate_comparison(family, selectors):
    key = family["id"]
    categories = family["selector"]["categories"]
    signature = family["selector"]["area"], tuple(sorted(categories))
    check(categories and len(categories) == len(set(categories)) and signature not in selectors,
          f"{key}: empty, repeated or overlapping comparison selector")
    selectors.add(signature)
    evidence = family["evidence"]
    facilities = family.get("facility_fields", [])
    check(evidence["group_by"] in ("category", "sector")
          and all(type(evidence[field]) is int and evidence[field] >= minimum for field, minimum in (
              ("minimum_records", 3), ("minimum_groups", 2), ("max_age_days", 1)))
          and len(facilities) == len(set(facilities))
          and set(evidence["require_documented"]) <= set(facilities) <= FACILITIES,
          f"{key}: invalid evidence threshold")
    for key, note in family.get("visitor_notes", {}).items():
        entity_id(key)
        check(set(note) == {"en", "fr", "source"} and https(note["source"])
              and all(isinstance(note[locale], str) and note[locale].strip() for locale in LOCALES),
              f"{family['id']}: invalid visitor note")


def validate_manifest(manifest):
    check(manifest["version"] == 1, "Unknown guide manifest version")
    families = manifest["families"]
    route_sources = read_sources(manifest.get("route_sources", {}))
    occupied = set(LEGACY_INTENTS) | {"/index.html", "/sitemap.xml", "/robots.txt"}
    ids, intents, selectors, titles = set(), set(LEGACY_INTENTS.values()), set(), set()
    for family in families:
        key, intent = family["id"], family["intent"]
        check(KEY.fullmatch(key) and key not in ids, f"Invalid or duplicate family ID {key}")
        check(KEY.fullmatch(intent) and intent not in intents, f"Duplicate or invalid intent {intent}")
        ids.add(key)
        intents.add(intent)
        check(family["template"] in ("comparison", "route-guide", "festive", "travel") and family["parent"] in LEGACY_INTENTS,
              f"{key}: unsupported template or parent")
        check(set(family["locales"]) == set(LOCALES), f"{key}: incomplete locale set")
        approval = family["approval"]
        check(set(approval) == {"content_reviewed", "index_release"}
              and all(type(value) is bool for value in approval.values()), f"{key}: invalid approvals")
        if family["template"] == "comparison":
            validate_comparison(family, selectors)
        elif family["template"] == "route-guide":
            check(family["layout"] in ("options", "steps"), f"{key}: invalid route layout")
            read_routes(family, route_sources)
        for locale, page in family["locales"].items():
            for field in ("title", "description", "intro", "planning"):
                value = page[field]
                check(isinstance(value, str) and len(value.strip()) >= 12, f"{key}: missing {locale} {field}")
                other = family["locales"]["en" if locale == "fr" else "fr"]
                check(value.strip().casefold() != other[field].strip().casefold(), f"{key}: untranslated {field}")
            title = (locale, " ".join(page["title"].casefold().split()))
            check(title not in titles, f"{key}: duplicate title")
            titles.add(title)
            for route in (page["route"], *page.get("aliases", [])):
                check(ROUTE.fullmatch(route) and route.startswith("/fr/") == (locale == "fr")
                      and route not in occupied, f"Invalid or colliding route {route}")
                occupied.add(route)
    return families


def eligible_data(as_of, extra=(), *, include_beaches=True):
    rows = [row for path in sorted((DATA / "snapshots").glob("*.json")) for row in read_json(path)]
    if include_beaches:
        rows.extend(beach_records(read_json(DATA / "beaches-public.json")))
    return snapshot(as_of, rows + list(extra), load_sources(DATA / "sources.json"), view="eligible")


def compare_records(family, data):
    check(data["view"] == "eligible", "Guide builds require the eligible data projection")
    as_of = parse_date(data["as_of"])
    evidence = family["evidence"]
    selector = family["selector"]
    group_field = evidence["group_by"]
    groups = defaultdict(list)
    documented = defaultdict(set)
    for entity in data["entities"].values():
        if entity["kind"] not in ("place", "amenity"):
            continue
        fields = {}
        for key in {"name.fr", "area", "category", "address", group_field, *family.get("facility_fields", [])}:
            fact = entity["fields"].get(key)
            if fact:
                sources = [source for source in fact["provenance"]
                           if 0 <= (as_of - parse_date(source["observed_on"])).days <= evidence["max_age_days"]
                           and (not source["expires_on"] or as_of < parse_date(source["expires_on"]))]
                if sources:
                    fields[key] = {**fact, "provenance": sources}
        values = {key: fact["value"] for key, fact in fields.items()}
        group = values.get(group_field)
        if (values.get("area") == selector["area"] and values.get("category") in selector["categories"]
                and values.get("name.fr") and group):
            groups[group].append((entity["id"], fields))
            for field in evidence["require_documented"]:
                if field in fields:
                    documented[field].add(group)
    groups = {key: sorted(rows, key=lambda row: (row[1]["name.fr"]["value"].casefold(), row[0]))
              for key, rows in sorted(groups.items())}
    count = sum(map(len, groups.values()))
    blockers = []
    if count < evidence["minimum_records"]:
        blockers.append("insufficient eligible records")
    if len(groups) < evidence["minimum_groups"]:
        blockers.append("insufficient comparison groups")
    for field in evidence["require_documented"]:
        if len(documented[field]) < evidence["minimum_groups"]:
            blockers.append(f"insufficient documented {field} coverage")
    return groups, count, blockers


def href_for(route, locale):
    return route + ("?lang=fr" if locale == "fr" else "")


def fragment(source, pattern):
    pieces = re.findall(pattern, source, flags=re.S)
    check(len(pieces) == 1, "Shared site template changed; review the generator integration")
    return pieces[0]


def shell(locale):
    about = (SITE / "about.html").read_text(encoding="utf-8")
    css = re.findall(r'<link rel="stylesheet" href="(/?styles/[^"]+)"\s*/?>', about)
    check(len(css) == 3, "Review shared guide styles")
    styles = "\n".join(f'<link rel="stylesheet" href="/{path.lstrip("/")}">' for path in css)
    menu = fragment(about, r'<script src="(/?scripts/menu\.[a-f0-9]+\.js)"></script>')
    navbar = fragment(about, r'<nav class="navbar">.*?</nav>')
    dock = fragment(about, r'<nav class="contact-shortcuts".*?</nav>')
    dock = re.sub(r"^[ \t]*<noscript>.*?</noscript>\n", "", dock, flags=re.M | re.S)
    commerce = fragment(about, r'<div class="enquiry-cta" data-enquiry-surface="guide">.*?</div>')
    cta = fragment(fragment(commerce, rf'<p lang="{locale}">.*?</p>'), r"<a .*?</a>")
    enquiry = fragment(cta, r'<a href="([^"]+)"')
    if locale == "fr":
        t = COPY[locale]
        navbar = (navbar.replace('href="/"', 'href="/?lang=fr"')
                  .replace(">Home<", f'>{t["home"]}<').replace(">About Us<", f'>{t["about"]}<')
                  .replace(">Contact & Booking<", f'>{t["booking"]}<')
                  .replace('aria-label="Toggle menu"', f'aria-label="{t["menu"]}"'))
        dock = (dock.replace("Contact shortcuts", t["shortcuts"])
                .replace("Enquire to Book", "Demander un séjour")
                .replace("/contact.html#enquiry", enquiry)
                .replace("Message on WhatsApp", t["whatsapp"])
                .replace("Visit us on Facebook", t["facebook"]))
    navbar = (navbar.replace('href="about.html"', f'href="{href_for("/about.html", locale)}"')
              .replace('href="contact.html"', f'href="{href_for("/contact.html", locale)}"'))
    return styles, menu.lstrip("/"), navbar, dock, cta


def record_sources(fields):
    return {(p["url"], p["attribution"], p["updated_on"])
            for fact in fields.values() for p in fact["provenance"] if p["source"] != "insee-cog"}


def record_markup(fields, locale, facility_fields, *, shared_source=False, note=None, level=3):
    t = COPY[locale]
    name = escape(fields["name.fr"]["value"])
    lines = [f'<li><h{level}>{name}</h{level}>']
    if note:
        lines.append(f'<p>{escape(note[locale])} <a href="{escape(note["source"])}">{t["source"]}</a></p>')
    if "address" in fields:
        lines.append(f'<p>{t["address"]} · {escape(fields["address"]["value"])}</p>')
    if facility_fields:
        lines.append("<dl>")
        for field in facility_fields:
            value = fields.get(field, {}).get("value")
            if value is None:
                label = t["unknown"]
            elif field == "shower_count":
                label = str(value)
            elif type(value) is bool:
                label = t["present" if value else "absent"]
            else:
                label = t[value]
            lines.append(f'<dt>{t[field]}</dt><dd>{label}</dd>')
        lines.append("</dl>")
    if not shared_source:
        for url, credit, updated in sorted(record_sources(fields), key=lambda p: (p[0], p[1], p[2] or "")):
            date_label = f' · {t["updated"]} <time datetime="{updated}">{updated}</time>' if updated else ""
            lines.append(f'<p>{escape(credit)}{date_label} · <a href="{escape(url)}">{t["source"]} · {name}</a></p>')
    return "\n".join([*lines, "</li>"])


def comparison_content(family, groups, locale):
    t, fmt = COPY[locale], escape
    facilities = family.get("facility_fields", [])
    sources = set().union(*(record_sources(fields) for rows in groups.values() for _, fields in rows))
    shared_source = bool(facilities and len(sources) == 1)
    credit_markup = ""
    if shared_source:
        url, credit, _ = next(iter(sources))
        credit_markup = (f'<p>{fmt(credit)}. <a href="{fmt(url)}">{t["source"]}</a> · '
                         f'<a href="https://www.etalab.gouv.fr/licence-ouverte-open-licence">{t["licence"]}</a></p>')
    rendered_groups = []
    jump_links = []
    for number, (group, rows) in enumerate(groups.items(), start=1):
        group_id = f"comparison-group-{number}"
        heading = fmt(t.get(group, group))
        jump_links.append(f'<li><a href="#{group_id}">{heading} ({len(rows)})</a></li>')
        notes = family.get("visitor_notes", {})
        records = "\n".join(
            record_markup(fields, locale, facilities, shared_source=shared_source, note=notes.get(key))
            for key, fields in rows)
        list_class = ' class="comparison-cards"' if facilities else ''
        rendered_groups.append(
            f'<section aria-labelledby="{group_id}"><h2 id="{group_id}" tabindex="-1">{heading}</h2>'
            f'<ul{list_class}>{records}</ul></section>')
    jump_nav = ""
    if facilities:
        count = sum(map(len, groups.values()))
        jump_nav = (f'<p><strong>{count} {t["entries"]}</strong></p>'
                    f'<nav class="group-links" aria-label="{t["sectors"]}"><ul>{"".join(jump_links)}</ul></nav>'
                    + credit_markup)
    return jump_nav, "".join(rendered_groups)


def render(family, locale, groups, related, preview, detail=""):
    page = family["locales"][locale]
    t = COPY[locale]
    fmt = escape
    other = "fr" if locale == "en" else "en"
    styles, menu, navbar, dock, cta = shell(locale)
    meta = '<meta name="robots" content="noindex,follow">' if preview else "\n".join([
        f'<link rel="canonical" href="{ORIGIN}{page["route"]}">',
        *(f'<link rel="alternate" hreflang="{code}" href="{ORIGIN}{family["locales"][code]["route"]}">'
          for code in LOCALES),
    ])
    if family["template"] == "route-guide":
        jump_nav, content = "", render_routes(groups, locale, family["layout"])
    elif family["template"] in ("festive", "travel"):
        jump_nav, content = "", groups[locale]
    else:
        jump_nav, content = comparison_content(family, groups, locale)
    extra = "\n".join(f'<li><a href="{entry["route"]}">{fmt(entry["title"])}</a></li>' for entry in related)
    label = f'<p>{t["preview"]}</p>' if preview else ""
    prefix = ""
    choice_style = """
.travel-choices { width: 100%; table-layout: fixed; border-collapse: collapse; overflow-wrap: anywhere; }
.travel-choices th, .travel-choices td { text-align: left; vertical-align: top; padding: .55rem; border: 1px solid #abcaca; }
.travel-choices th:first-child { width: 32%; hyphens: auto; }
.travel-choices thead { background: #005e69; color: white; }
.travel-choices tbody th { background: #eef5f5; }
.travel-choices td { background: white; }
.travel-choices p { margin: 0 0 .4rem; }
.travel-choices a { display: inline-block; padding: .5rem 0; color: #005e69; }""" if family.get("choice_table") else ""
    if family.get("travel_pages_source"):
        prefix = ("---\nlayout: null\n---\n"
                  "{% assign travel_day = site.time | date: '%Y%m%d' | plus: 0 %}")
    return prefix + f'''<!doctype html>
<html lang="{locale}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{fmt(page.get("search_title", page["title"]))} | Apart Antibes</title>
<meta name="description" content="{fmt(page["description"])}">
{meta}
<link rel="icon" href="/images/favicon.png">
{styles}
<style>
main h1 {{ line-height: 1.2; text-wrap: balance; }}
.group-links ul {{ display: flex; flex-wrap: wrap; gap: .5rem; padding: 0; list-style: none; }}
.group-links a {{ display: inline-flex; align-items: center; min-height: 44px; padding: 0 .75rem;
  color: #005e69; background: #eef5f5; border: 1px solid #c9dedf; border-radius: .35rem; }}
.comparison-cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr));
  gap: .75rem; list-style: none; padding: 0; }}
.comparison-cards > li {{ border: 1px solid #d5dfdf; border-radius: .4rem; background: #fff; padding: .75rem; }}
.comparison-cards h3 {{ margin: 0 0 .5rem; font-size: 1rem; }}
.comparison-cards dl {{ display: grid; grid-template-columns: 1fr 1fr; gap: .35rem .6rem; margin: 0; }}
.comparison-cards dt {{ font-weight: 600; }}
.comparison-cards dd {{ margin: 0; }}{choice_style}
</style>
</head>
<body class="with-contact-dock">
<div class="contact-dock-page" tabindex="0" role="region" aria-label="{t["content"]}">
{navbar}
<main class="container">
<p><a href="{href_for(family["parent"], locale)}">{t["about"]}</a> · <a lang="{other}" href="{family["locales"][other]["route"]}">{t["language"]}</a></p>
<h1>{fmt(page["title"])}</h1>
{label}
<p>{fmt(page["intro"])}</p>{detail}
{jump_nav}
{content}
<section>
<h2>{t["planning"]}</h2>
<p>{fmt(page["planning"])}</p>
</section>
<section>
<h2>{t["related"]}</h2>
<div class="enquiry-cta" data-enquiry-surface="guide">{cta}</div>
{f"<ul>{extra}</ul>" if extra else ""}
</section>
</main>
</div>
<div class="contact-dock">{dock}</div>
<script src="/{menu}" defer></script>
</body>
</html>
'''


def base_files():
    names = ["index.html", "about.html", "contact.html", "sitemap.xml", "robots.txt", "CNAME",
             "README.md", "googlee070c71e8e027499.html"]
    for folder, suffixes in (("images", {".png", ".jpg"}), ("styles", {".css"}), ("scripts", {".js"})):
        names.extend(p.relative_to(SITE).as_posix() for p in sorted((SITE / folder).iterdir())
                     if p.is_file() and p.suffix in suffixes)
    for folder in ("tools", "fr/outils"):
        names.extend(path.relative_to(SITE).as_posix() for path in sorted((SITE / folder).glob("*"))
                     if path.is_file() and path.suffix in {".html", ".js", ".css"})
    return names


def baseline_content(name):
    data = (SITE / name).read_bytes()
    if name not in ("index.html", "about.html", "contact.html", "sitemap.xml"):
        return data
    if GUIDE_START not in data and GUIDE_END not in data:
        return data
    check(data.count(GUIDE_START) == data.count(GUIDE_END) == 1,
          f"{name}: invalid generated guide block")
    start = data.index(GUIDE_START)
    end = data.index(GUIDE_END, start) + len(GUIDE_END)
    suffix = data[end:]
    check(suffix.startswith((b"\r\n", b"\n")), f"{name}: invalid generated guide boundary")
    return data[:start] + suffix.removeprefix(b"\r\n" if suffix.startswith(b"\r\n") else b"\n")


def add_guide_block(source, anchor, content):
    check(source.count(anchor) == 1 and GUIDE_START not in source, "Review the guide insertion point")
    newline = b"\r\n" if b"\r\n" in source else b"\n"
    block = newline.join([GUIDE_START, content.encode().replace(b"\n", newline), GUIDE_END, b""])
    return source.replace(anchor, block + anchor, 1)


def build(output, manifest, data, *, preview=False, release_requested=False, festive_candidate=False, render_pages=False,
          cannes_candidate=False, annual_candidate=False, winter_candidate=False, inventory=None):
    check(not annual_candidate or preview, "Annual events candidate requires preview")
    check(not cannes_candidate or preview, "Cannes candidate is preview-only")
    check(not (preview and release_requested), "Choose preview or release")
    check(not (festive_candidate and winter_candidate), "Review one seasonal cohort at a time")
    check(not (festive_candidate or winter_candidate) or preview or release_requested,
          "Choose a seasonal preview or release candidate")
    families = validate_manifest(manifest)
    approval = manifest.get("festive_release") if release_requested and not festive_candidate else None
    festive_families = (festive.approved_families(manifest["festive"], approval) if approval
                        else festive.families(manifest["festive"]) if festive_candidate else [])
    pages_source = bool(approval) and not render_pages
    if festive_families:
        validate_manifest({**manifest, "families": [*families, *festive_families]})
    if winter_candidate:
        seasonal_register = [*festive.families(manifest["festive"]), *winter.families(manifest["winter"])]
        validate_manifest({**manifest, "families": [*families, *seasonal_register]})
    output = output.resolve()
    check(not output.is_relative_to(SITE), "Build outside the site checkout")
    check(not output.exists(), "Build output must be a new directory")
    report, selected = {}, []
    sources = read_sources(manifest.get("route_sources", {}))
    for family in families:
        if family["template"] == "route-guide":
            groups = read_routes(family, sources)
            size, blockers = len(groups), route_evidence_blockers(groups, data)
            group_count = 1
        else:
            groups, size, blockers = compare_records(family, data)
            group_count = len(groups)
        release = not blockers and all(family["approval"].values())
        emitted = not blockers and (preview or (release and release_requested))
        report[family["id"]] = {"records": size, "groups": group_count, "evidence_blockers": blockers,
                                "release_approved": release, "emitted": emitted}
        if emitted:
            selected.append((family, groups))
    if festive_families:
        as_of = parse_date(data["as_of"])
        if approval:
            seasonal, statuses = festive.approved_content(manifest["festive"], festive_families, as_of,
                                                         pages_source=pages_source)
        else:
            seasonal, statuses = festive.select(manifest["festive"], festive_families, as_of, preview=preview)
        report.update(statuses)
        selected.extend(seasonal)
    cannes_approval = manifest.get("cannes_release") if release_requested and not festive_candidate else None
    cannes_source = bool(cannes_approval) and not render_pages
    if cannes_candidate or cannes_approval:
        cannes, statuses = cannes_events.select(manifest["cannes"], parse_date(data["as_of"]),
                                               approval=cannes_approval, pages_source=cannes_source)
        validate_manifest({**manifest, "families": [*families, *festive_families, *(f for f, _ in cannes)]})
        selected.extend(cannes)
        report.update(statuses)
    annual_approval = manifest.get("annual_release") if release_requested and not festive_candidate else None
    annual_source = bool(annual_approval) and not render_pages
    if annual_candidate or annual_approval:
        annual, statuses = annual_events.select(manifest["annual_events"], parse_date(data["as_of"]),
                                                 approval=annual_approval, pages_source=annual_source)
        validate_manifest({**manifest, "families": [*families, *(f for f, _ in selected if f not in families),
                                                   *(f for f, _ in annual)]})
        selected.extend(annual)
        report.update(statuses)
    winter_approval = manifest.get("winter_release") if release_requested and not (festive_candidate or winter_candidate) else None
    winter_source = bool(winter_approval) and not render_pages
    if winter_approval or winter_candidate:
        as_of = parse_date(data["as_of"])
        if winter_approval:
            seasonal, statuses = winter.approved(manifest["winter"], winter_approval, as_of, pages_source=winter_source)
        else:
            seasonal, statuses = winter.select(manifest["winter"], as_of, preview=preview)
        report.update(statuses)
        validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                    *(family for family, _ in seasonal)]})
        selected.extend(seasonal)
    with TemporaryDirectory(prefix=".apart-guides-", dir=output.parent) as temporary:
        staging = Path(temporary) / "site"
        staging.mkdir()
        if (preview and manifest.get("travel_preview")) or (release_requested and not festive_candidate
                                                         and manifest.get("travel_release")):
            from travel_guides import select
            travel, status = select(manifest["travel_guides"], manifest["travel_release"],
                                    parse_date(data["as_of"]), pages_source=release_requested and not render_pages)
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in travel)]})
            selected.extend(travel)
            report.update(status)
        if manifest.get("annual_comparisons") and (annual_approval or (annual_candidate and manifest.get("travel_preview"))):
            from annual_comparisons import choose
            comparison, comparisons_report = choose(manifest["annual_comparisons"], manifest["annual_events"],
                                                     selected, parse_date(data["as_of"]))
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in comparison)]})
            selected.extend(comparison)
            report["annual_comparisons"] = comparisons_report
        details = station_details(manifest, selected, data, preview=preview, release_requested=release_requested)
        if manifest.get("rail_disruption") and release_requested:
            from rail_disruption import inject
            for route, block in inject(manifest["rail_disruption"], selected, parse_date(data["as_of"]),
                                       pages_source=not render_pages).items():
                details[route] = details.get(route, "") + block
        # Only link selected owners, including in partial previews.
        owners = {family["id"]: family["locales"] for family, _ in selected}
        for target, _ in selected:
            for owner, labels in target.get("links_from", {}).items():
                if owner not in owners:
                    continue
                check(owner != target["id"], "Travel link cannot target itself")
                for locale in LOCALES:
                    route = owners[owner][locale]["route"]
                    dest = target["locales"][locale]["route"]
                    details[route] = details.get(route, "") + (
                        f'<p class="trip-option"><a href="{escape(dest)}">{escape(labels[locale])}</a></p>')
                    if target.get("reciprocal_discovery"):
                        title = owners[owner][locale]["title"]
                        details[dest] = details.get(dest, "") + (
                            f'<p class="trip-option"><a href="{escape(route)}">{escape(title)}</a></p>')
        if manifest.get("semantic_navigation") and (release_requested or manifest.get("travel_preview")):
            from semantic_navigation import inject
            hubs, context_links = inject(manifest["semantic_navigation"], selected)
            if hubs:
                validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                            *(family for family, _ in hubs)]})
                selected.extend(hubs)
                for route, block in context_links.items():
                    details[route] = details.get(route, "") + block
                report["semantic_navigation"] = {"hubs": len(hubs), "context_pages": len(context_links)}
        if manifest.get("stay_decisions") and (release_requested or manifest.get("travel_preview")):
            from stay_decisions import select as stay_decisions
            decisions, modules, facts = stay_decisions(manifest["stay_decisions"], selected,
                                                       parse_date(data["as_of"]), (SITE / "index.html").read_text())
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in decisions)]})
            selected.extend(decisions)
            for route, module in modules.items():
                details[route] = details.get(route, "") + module
            report["stay_decisions"] = {"pages": len(decisions), "modules": len(modules), "sources": facts}
        if manifest.get("transport_decisions") and (release_requested or manifest.get("travel_preview")):
            from transport_decisions import select as transport_decisions
            decisions, modules, facts = transport_decisions(manifest["transport_decisions"], selected,
                                                            parse_date(data["as_of"]), (SITE / "index.html").read_text(),
                                                            pages_source=release_requested and not render_pages)
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in decisions)]})
            selected.extend(decisions)
            for route, module in modules.items():
                details[route] = details.get(route, "") + module
            report["transport_decisions"] = {"pages": len(decisions), "modules": len(modules), "sources": facts}
        if manifest.get("stay_itineraries") and (release_requested or manifest.get("travel_preview")):
            from stay_itineraries import select as itineraries
            stays = itineraries(manifest["stay_itineraries"], selected)
            if stays:
                validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                            *(family for family, _ in stays)]})
                selected.extend(stays)
                report["stay_itineraries"] = {"plans": len(stays)}
        if manifest.get("stay_options") and (release_requested or manifest.get("travel_preview")):
            from stay_itineraries import options
            choices, facts = options(manifest["stay_options"], selected, parse_date(data["as_of"]))
            for route, module in choices.items():
                details[route] = details.get(route, "") + module
            report["stay_options"] = {"surfaces": len(choices), "sources": facts}
        if manifest.get("event_stay") and (release_requested or (manifest.get("travel_preview") and cannes_candidate)):
            from event_stay import generate
            decisions, modules, editions_report = generate(manifest["event_stay"], selected, parse_date(data["as_of"]),
                                                                            pages_source=release_requested and not render_pages)
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in decisions)]})
            selected.extend(decisions)
            for route, module in modules.items():
                details[route] = details.get(route, "") + module
            report["event_stay"] = {"pages": len(decisions), "modules": len(modules), "editions": editions_report}
        if manifest.get("beach_choices") and (release_requested or manifest.get("travel_preview")):
            from beach_choices import generate as beach_choices
            decisions, modules, facts = beach_choices(manifest["beach_choices"], selected, parse_date(data["as_of"]),
                                                      projection=read_json(DATA / "beaches-public.json"),
                                                      pages_source=release_requested and not render_pages)
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in decisions)]})
            selected.extend(decisions)
            for route, module in modules.items():
                details[route] = details.get(route, "") + module
            report["beach_choices"] = {"pages": len(decisions), "modules": len(modules), "sources": facts}
        if manifest.get("destination_choices") and (release_requested or manifest.get("travel_preview")):
            from destination_choices import generate as destination_choices
            visits, modules, facts = destination_choices(manifest["destination_choices"], selected, parse_date(data["as_of"]),
                                                         pages_source=release_requested and not render_pages)
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in visits)]})
            selected.extend(visits)
            for route, module in modules.items():
                details[route] = details.get(route, "") + module
            report["destination_choices"] = {"pages": len(visits), "modules": len(modules), "sources": facts}
        if manifest.get("seasonal_stays") and (release_requested or (manifest.get("travel_preview") and festive_candidate)):
            from seasonal_stays import generate as seasonal_stays
            visits, modules, facts = seasonal_stays(manifest["seasonal_stays"], manifest["travel_guides"]["climate"],
                                                     selected, parse_date(data["as_of"]))
            validate_manifest({**manifest, "families": [*(family for family, _ in selected),
                                                        *(family for family, _ in visits)]})
            selected.extend(visits)
            for route, module in modules.items():
                details[route] = details.get(route, "") + module
            report["seasonal_stays"] = {"pages": len(visits), "modules": len(modules), "sources": facts}
        if manifest.get("post_research_links") and (release_requested or manifest.get("travel_preview")):
            from post_research_links import inject
            for route, block in inject(manifest["post_research_links"], selected, details).items():
                details[route] = details.get(route, "") + block
        if manifest.get("museum_admission") and (release_requested or manifest.get("travel_preview")):
            from museum_admission import inject
            additions, facts = inject(manifest["museum_admission"], selected, parse_date(data["as_of"]),
                                      pages_source=release_requested and not render_pages)
            for route, block in additions.items():
                details[route] = details.get(route, "") + block
            report["museum_admission"] = facts
        if manifest.get("culture_transport_links") and (release_requested or manifest.get("travel_preview")):
            from post_research_links import inject
            for route, block in inject(manifest["culture_transport_links"], selected, details).items():
                details[route] = details.get(route, "") + block
        if manifest.get("accessibility_handover") and (release_requested or manifest.get("travel_preview")):
            from accessibility_handover import inject
            additions, facts = inject(manifest["accessibility_handover"], selected, parse_date(data["as_of"]),
                                      pages_source=release_requested and not render_pages)
            for route, block in additions.items():
                details[route] = details.get(route, "") + block
            report["accessibility_handover"] = facts
        if inventory is not None:
            check(not preview and release_requested, "Canonical inventory requires a real release")
            inventory.extend(family for family, _ in selected)
        write_site(staging, selected, preview, details, festive_pages_source=pages_source, cannes_pages_source=cannes_source,
                   annual_pages_source=annual_source, winter_pages_source=winter_source)
        staging.rename(output)
    return report


def station_details(manifest, selected, data, *, preview, release_requested):
    config = manifest.get("beach_stations")
    if not config or not (preview or (release_requested and config.get("index_release") is True)):
        return {}
    beach_stations.validate(config)
    families = {family["id"]: (family["locales"], groups) for family, groups in selected}
    target, comparator = config["target"], config["comparison"]
    if target not in families:
        return {}
    comparisons, rows = families.get(comparator, ({}, {}))
    matched = beach_stations.groups_for(config, data["as_of"], rows)
    details = {}
    for locale in LOCALES:
        route = families[target][0][locale]["route"]
        comparison = comparisons.get(locale, {}).get("route")
        details[route] = "\n" + beach_stations.render(config, matched, locale, comparison, record_markup)
        if preview and comparison:
            entry = beach_stations.link(route + beach_stations.ANCHOR, config["locales"][locale]["heading"])
            details[comparison] = f"\n<p>{entry}</p>"
    return details


def write_site(output, selected, preview, details, *, festive_pages_source=False, cannes_pages_source=False,
               annual_pages_source=False, winter_pages_source=False):
    for name in base_files():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(baseline_content(name))
    if preview:
        for name in ("index.html", "about.html", "contact.html"):
            path = output / name
            source = path.read_bytes()
            path.write_bytes(source.replace(b"</head>", b'<meta name="robots" content="noindex,follow">\n</head>', 1))

    parent_links = defaultdict(list)
    public_routes = []
    for family, groups in selected:
        for locale in LOCALES:
            page = family["locales"][locale]
            route = page["route"]
            related = [other["locales"][locale] for other, _ in selected
                       if family["template"] in ("comparison", "route-guide")
                       and other["template"] in ("comparison", "route-guide")
                       and other["id"] != family["id"] and other["parent"] == family["parent"]
                       and (preview or family["template"] == "route-guide" or other["template"] == "comparison")]
            target = output / route.lstrip("/")
            target.parent.mkdir(parents=True, exist_ok=True)
            html = render(family, locale, groups, related, preview, details.get(route, ""))
            if cannes_pages_source and family["intent"] == family["id"] + "-stay-from-antibes":
                html = ("---\nlayout: null\n---\n"
                        "{% assign cannes_day = site.time | date: '%Y%m%d' | plus: 0 %}" + html)
            elif family.get("event_review_pages_source"):
                html = "---\nlayout: null\n---\n" + html
            elif winter_pages_source and family.get("winter"):
                html = ("---\nlayout: null\n---\n"
                        "{% assign winter_day = site.time | date: '%Y%m%d' | plus: 0 %}" + html)
            elif festive_pages_source and family["template"] == "festive" and not (family.get("annual") or family.get("winter")):
                html = ("---\nlayout: null\n---\n"
                        "{% assign festive_day = site.time | date: '%Y%m%d' | plus: 0 %}" + html)
            if annual_pages_source and family.get("annual"):
                html = ("---\nlayout: null\n---\n"
                        "{% assign annual_day = site.time | date: '%Y%m%d' | plus: 0 %}" + html)
            target.write_text(html, encoding="utf-8")
            link = (locale, route, page["title"], family["id"])
            parent_links[family["parent"]].append(link)
            if family["template"] == "route-guide" and family["parent"] != "/":
                parent_links["/"].append(link)
            if not preview:
                public_routes.append(route)
                for alias in page.get("aliases", []):
                    path = output / alias.lstrip("/")
                    path.write_text(f'<!doctype html><html lang="{locale}"><meta charset="utf-8">'
                                    f'<meta name="robots" content="noindex,follow">'
                                    f'<link rel="canonical" href="{ORIGIN}{route}">'
                                    f'<meta http-equiv="refresh" content="0; url={route}">'
                                    f'<title>{escape(page["title"])}</title>'
                                    f'<p><a href="{route}">{escape(page["title"])}</a></p></html>\n',
                                    encoding="utf-8")
    for parent, entries in parent_links.items():
        target = output / (parent.lstrip("/") or "index.html")
        source = target.read_bytes()
        if parent == "/about.html":
            import guide_discovery
            section = guide_discovery.render(entries)
        else:
            links = "\n".join(f'<li lang="{locale}"><a href="{route}">{escape(title)}</a></li>'
                              for locale, route, title, _ in entries)
            section = f'<nav class="container" aria-label="Guides"><ul>\n{links}\n</ul></nav>'
        target.write_bytes(add_guide_block(source, b"<footer>", section))
    if public_routes:
        target = output / "sitemap.xml"
        original = target.read_bytes()
        XML.fromstring(original)
        new = "\n".join(f"   <url><loc>{ORIGIN}{route}</loc></url>" for route in sorted(public_routes))
        target.write_bytes(add_guide_block(original, b"</urlset>", new))


def site_manifest():
    manifest = read_json(ROOT / "families.json")
    manifest["travel_guides"] = seasonal = read_json(ROOT / "travel-guides.json")
    for filename in ("travel-reserve.json", "travel-heritage.json", "travel-west.json", "travel-family.json", "travel-inland.json", "travel-luggage.json", "travel-cycle.json", "travel-saint-tropez.json", "travel-beach-rail.json", "travel-garden-choice.json", "travel-coastal-walk.json", "travel-boat-choice.json", "travel-snow-bus.json", "travel-antibes-map.json"):
        reserve = read_json(ROOT / filename)
        check(set(reserve) == {"version", "sources", "guides"} and reserve["version"] == seasonal["version"],
              f"Invalid travel reserve schema: {filename}")
        for group in ("sources", "guides"):
            additions = reserve[group]
            check(isinstance(additions, dict) and not seasonal[group].keys() & additions.keys(),
                  f"Duplicate seasonal travel {group} in reserve data")
            seasonal[group].update(additions)
    manifest["travel_release"] = read_json(ROOT / "travel-release.json")
    manifest["semantic_navigation"] = read_json(ROOT / "semantic-navigation.json")
    manifest["stay_itineraries"] = read_json(ROOT / "stay-itineraries.json")
    manifest["museum_admission"] = read_json(ROOT / "museum-admission.json")
    manifest["culture_transport_links"] = read_json(ROOT / "culture-transport-links.json")
    manifest["accessibility_handover"] = read_json(ROOT / "accessibility-handover.json")
    manifest["stay_options"] = read_json(ROOT / "stay-options.json")
    manifest["post_research_links"] = read_json(ROOT / "post-research-links.json")
    manifest["stay_decisions"] = read_json(ROOT / "stay-decisions.json")
    manifest["transport_decisions"] = read_json(ROOT / "transport-decisions.json")
    routes = read_json(ROOT / "car-free.json")
    check(routes["version"] == 1, "Unknown car-free route schema")
    manifest["families"].extend(routes["families"])
    manifest["route_sources"] = routes["sources"]
    if (ROOT / "rail-disruption.json").is_file():
        manifest["rail_disruption"] = read_json(ROOT / "rail-disruption.json")
    manifest["beach_stations"] = read_json(ROOT / "beach-stations.json")
    manifest["beach_choices"] = read_json(ROOT / "beach-choices.json")
    manifest["destination_choices"] = read_json(ROOT / "destination-choices.json")
    manifest["seasonal_stays"] = read_json(ROOT / "seasonal-stays.json")
    manifest["festive"] = read_json(ROOT / "festive.json")
    manifest["festive_release"] = read_json(ROOT / "festive-release.json")
    manifest["cannes"] = read_json(ROOT / "cannes-events.json")
    manifest["cannes_release"] = read_json(ROOT / "cannes-release.json")
    manifest["event_stay"] = read_json(ROOT / "event-stay.json")
    manifest["annual_events"] = read_json(ROOT / "annual-events.json")
    manifest["annual_release"] = read_json(ROOT / "annual-release.json")
    manifest["annual_comparisons"] = read_json(ROOT / "annual-comparisons.json")
    manifest["winter"] = read_json(ROOT / "winter.json")
    if (ROOT / "winter-release.json").is_file():
        manifest["winter_release"] = read_json(ROOT / "winter-release.json")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--travel-candidate", action="store_true", help="Include M/N/O routes in noindex preview")
    parser.add_argument("--as-of", required=True, type=parse_date)
    parser.add_argument("--output", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--release", action="store_true")
    parser.add_argument("--beach-workbook", type=Path)
    parser.add_argument("--render-pages", action="store_true", help="Render a dated HTML fixture instead of Pages source templates")
    parser.add_argument("--festive-candidate", action="store_true", help="Include seasonal pages in a disposable build")
    parser.add_argument("--cannes-candidate", action="store_true", help="Include Cannes guides in noindex preview only")
    parser.add_argument("--annual-candidate", action="store_true", help="Include annual event preview")
    parser.add_argument("--winter-candidate", action="store_true", help="Include winter pages in a disposable build")
    args = parser.parse_args()
    if args.travel_candidate and not args.preview:
        parser.error("--travel-candidate requires --preview")
    try:
        if args.beach_workbook:
            check(args.beach_workbook.stat().st_size <= LIMIT, "Workbook exceeds the compressed size limit")
            verify_workbook(args.beach_workbook.read_bytes(), read_json(DATA / "beaches-public.json"))
        manifest = site_manifest()
        if args.travel_candidate:
            manifest["travel_preview"] = True
        print(dump(build(args.output, manifest,
                         eligible_data(args.as_of), preview=args.preview,
                         release_requested=args.release, festive_candidate=args.festive_candidate,
                         render_pages=args.render_pages, cannes_candidate=args.cannes_candidate, annual_candidate=args.annual_candidate,
                         winter_candidate=args.winter_candidate)), end="")
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, f"guides: {error}\n")


if __name__ == "__main__":
    main()
