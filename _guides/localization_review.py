"""Review existing bilingual guide equivalents in an isolated noindex export."""
import argparse
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from build import LOCALES, ORIGIN, SITE, build, eligible_data, parse_date, read_routes, read_sources, route_evidence_blockers, site_manifest

EQUIVALENTS = (
    ("antibes-base-beach-and-old-town", "sejour-antibes-plage-et-vieille-ville"),
    ("nice-airport-to-antibes-by-train", "aeroport-nice-antibes-en-train"),
    ("antibes-without-car", "antibes-sans-voiture"),
    ("three-day-car-free-antibes-itinerary", "itineraire-3-jours-antibes-sans-voiture"),
    ("when-to-stay-in-antibes-by-interest", "quand-sejourner-antibes-selon-vos-envies"),
)
LABELS = {"en": "Localization review", "fr": "Vérification des traductions"}
SEO = re.compile(r'<link\b[^>]*\brel=["\'](?:canonical|alternate)["\'][^>]*>', re.I)
ROBOTS = re.compile(r'<meta\b[^>]*\bname=["\']robots["\'][^>]*>', re.I)


class Metadata(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.links = []
        self.language = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.language = attrs.get("lang")
        if tag in {"a", "link"}:
            self.links.append(attrs)


def audit_pair(root, paths):
    for locale, path in paths.items():
        markup = Metadata((root / path.lstrip("/")).read_text())
        links = markup.links
        expected = {lang: ORIGIN + route for lang, route in paths.items()}
        if (markup.language != locale
                or [link.get("href") for link in links if link.get("rel") == "canonical"] != [expected[locale]]
                or sorted((link.get("hreflang", ""), link.get("href", "")) for link in links
                          if link.get("rel") == "alternate" and "hreflang" in link) != sorted(expected.items())):
            raise ValueError(f"Invalid language or reciprocal metadata: {path}")
        other = next(lang for lang in paths if lang != locale)
        if not any(link.get("href") == paths[other] and link.get("lang") == other for link in links):
            raise ValueError(f"Missing visible language link: {path}")
        enquiry = "/contact.html" + ("?lang=fr" if locale == "fr" else "") + "#enquiry"
        if not any(link.get("href") == enquiry for link in links):
            raise ValueError(f"Missing existing inquiry destination: {path}")


def typed_gate(manifest, locale, as_of):
    if locale not in LOCALES:
        raise ValueError(f"Unsupported review locale: {locale}")
    sources = read_sources(manifest["route_sources"])
    families = {family["id"]: family for family in manifest["families"]}
    for key in ("nice-airport-antibes-train", "antibes-car-free"):
        family = families.get(key)
        if not family or family["template"] != "route-guide" or set(family["locales"]) != set(LOCALES):
            raise ValueError(f"Missing bilingual typed guide: {key}")
        records = read_routes(family, sources)
        # A future or expired source cannot qualify a translated route.
        if not records or route_evidence_blockers(records, eligible_data(as_of)):
            raise ValueError(f"Missing current route evidence: {family['id']}")


def generate(output, locale, as_of):
    manifest = site_manifest()
    typed_gate(manifest, locale, as_of)
    output = output.resolve()
    if output.exists() or output.is_relative_to(SITE):
        raise ValueError("Use a new output directory outside the checkout")
    with TemporaryDirectory(dir=output.parent) as directory:
        staging = Path(directory) / "site"
        build(staging, manifest, eligible_data(as_of), release_requested=True, render_pages=True)
        pairs = [{"en": f"/guides/{en}.html", "fr": f"/fr/guides/{fr}.html"} for en, fr in EQUIVALENTS]
        for paths in pairs:
            audit_pair(staging, paths)
        urls = ElementTree.parse(staging / "sitemap.xml").findall(".//{*}loc")
        print(f"Inventory: {len(urls)} sitemap entries, {len(pairs)} reviewed pairs. locales={','.join(LOCALES)}")
        (staging / "sitemap.xml").unlink()
        (staging / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        for verification in staging.glob("google*.html"):
            if verification.read_text().startswith("google-site-verification:"):
                verification.unlink()
        for page in staging.rglob("*.html"):
            content = SEO.sub("", ROBOTS.sub("", page.read_text()))
            content = re.sub(r'<script src="/?scripts/cookies[.]js[^"]*"[^>]*></script>', "", content)
            marker = '<meta name="robots" content="noindex,follow">'
            if "</head>" in content:
                content = content.replace("</head>", marker + "\n</head>", 1)
            else:
                content = content.replace("<!doctype html>", "<!doctype html>" + marker, 1)
            page.write_text(content)
        about = staging / "about.html"
        about.write_text(about.read_text().replace("</body>",
            f'<p><a lang="{locale}" href="/_localization-review.html">{LABELS[locale]}</a></p></body>', 1))
        links = "".join(
            f'<li><a lang="{lang}" href="{path}">{escape(path.split("/")[-1].removesuffix(".html").replace("-", " "))}</a></li>'
            for paths in pairs for lang, path in paths.items())
        (staging / "_localization-review.html").write_text(
            f'<!doctype html><html lang="{locale}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex,follow">'
            f'<title>{LABELS[locale]}</title></head><body><main><h1>{LABELS[locale]}</h1><ul>{links}</ul></main></body></html>')
        staging.rename(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--locale", required=True)
    cli.add_argument("--as-of", type=parse_date, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    try:
        generate(args.output, args.locale, args.as_of)
    except (OSError, ValueError, KeyError) as error:
        cli.exit(1, f"localization review: {error}\n")
