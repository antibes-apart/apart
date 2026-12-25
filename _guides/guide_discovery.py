"""Group published About links by visitor decision, without JavaScript or replicas."""
from collections import defaultdict
from html import escape

from pipeline import check

GROUPS = (
    ("travel", "Getting here & getting around", "Venir et se déplacer", {
        "antibes-car-free", "riviera-ter-day-trips", "nice-airport-antibes-train", "antibes-car-or-public-transport",
        "riviera-transport-pass", "riviera-luggage-storage", "riviera-coastal-cycle-rail",
    }),
    ("local", "Things to do in Antibes", "Que faire à Antibes ?", {
        "public-beach-comparison", "antibes-sand-or-pebbles", "picasso-museum-antibes", "fort-carre-antibes", "cap-antibes-coastal-path",
        "antibes-map-orientation", "antibes-provencal-market", "antibes-rainy-day", "antibes-with-toddlers", "free-things-to-do-antibes",
    }),
    ("trips", "Day trips from Antibes", "Excursions depuis Antibes", {
        "grasse", "biot", "saint-paul-de-vence", "lerins", "eze", "vallauris", "riviera-hilltop-villages", "riviera-public-beaches-by-train", "riviera-garden-day-trips", "riviera-coastal-walk-choice", "riviera-boat-trip-choice", "riviera-snow-bus-choice", "riviera-market-choice", "ventimiglia-day-trip", "nice-old-town-castle-hill", "riviera-family-nature-science", "riviera-inland-rail-choice",
        "vence", "villefranche-sur-mer", "maurice-rouvier-promenade", "mougins-museums", "haut-de-cagnes-grimaldi",
        "menton-garavan-gardens", "nice-cimiez-museums", "beaulieu-cap-ferrat-villas",
        "monaco-rocher-visits", "roquebrune-castle-cap-moderne",
        "cannes-suquet-vieux-port", "frejus-roman-cloister", "saint-tropez-without-car", "art-design-day-trips",
        "cap-dramont-coastal-choice", "valbonne-village-day-choice",
        "three-day-car-free-stay", "four-day-family-car-free-stay", "five-day-cultural-stay", "weekend-antibes-local-stay", "seven-day-antibes-coast-markets-stay",
    }),
    ("stay", "Where to stay on the Riviera", "Où séjourner sur la Côte d’Azur ?", {
        "self-catering-holiday-antibes", "beach-old-town-stay-antibes",
        "antibes-vs-nice", "antibes-vs-cannes", "antibes-vs-juan-les-pins", "antibes-vs-menton", "antibes-vs-monaco",
    }),
    ("season", "When to visit Antibes", "Quand visiter Antibes ?", {
        "antibes-season-by-interest", "antibes-month-1", "antibes-month-2", "antibes-month-4", "antibes-month-9", "antibes-month-11",
    }),
    ("events", "Festivals, sport & events", "Festivals, sport et événements", {
        "riviera-christmas-markets", "antibes-christmas-market", "nice-christmas-market",
        "cannes-christmas-market", "monaco-christmas-village", "mipim", "film", "lions", "mipcom", "yacht", "riviera-museum-weekend",
        "jazz-a-juan", "voiles-antibes", "antibes-art-fair", "grasse-expo-rose", "monte-carlo-masters",
        "monaco-grand-prix", "nice-cannes-marathon", "nice-carnival", "menton-lemon-festival",
        "mandelieu-mimosa-festival", "violet-festival-tourrettes", "monte-carlo-rally",
        "monaco-yacht-show", "monaco-e-prix", "cannes-games-festival-day-from-antibes", "canneseries-screening-trip-from-antibes", "voiles-antibes-compare-monaco-grand-prix",
    }),
)
FALLBACK = ("other", "Other travel guides", "Autres guides de voyage", set())


def group_register():
    index = {}
    for key, _, _, families in GROUPS:
        check(not (families & index.keys()), "A guide family belongs to more than one topic")
        index.update(dict.fromkeys(families, key))
    return index


def render(entries):
    """Emit every selected canonical once. Unknown future IDs remain discoverable."""
    groups = group_register()
    by_locale = defaultdict(list)
    for locale, route, title, family in entries:
        by_locale[locale].append((route, title, groups.get(family, "other")))
    check(set(by_locale) <= {"en", "fr"}, "Unexpected guide language")
    check(len({route for _, route, _, _ in entries}) == len(entries), "Duplicate guide discovery route")
    chunks = [
        '<nav id="travel-guides" class="container" aria-label="Guides">',
        '<h2><span lang="en">Travel guides</span> <span aria-hidden="true">/</span> '
        '<span lang="fr">Guides de voyage</span></h2>',
        '<p><a href="#guides-en" lang="en">English guides</a> <span aria-hidden="true">·</span> '
        '<a href="#guides-fr" lang="fr">Guides en français</a></p>',
    ]
    for locale, heading, other, switch, note in (
        ("en", "English guides", "fr", "Guides en français", "Open a topic to find the guides for your plans."),
        ("fr", "Guides en français", "en", "English guides", "Ouvrez une rubrique pour trouver les guides utiles à votre séjour."),
    ):
        chunks.append(f'<section lang="{locale}"><h3 id="guides-{locale}" tabindex="-1">{heading}</h3>')
        chunks.append(f'<p>{note} <a href="#guides-{other}" lang="{other}">{switch}</a></p>')
        for key, en, fr, _ in (*GROUPS, FALLBACK):
            matching = [(route, title) for route, title, group in by_locale[locale] if key == group]
            if not matching:
                continue
            title = en if locale == "en" else fr
            chunks.append(f'<details id="guides-{locale}-{key}" style="margin-block:.45rem;">'
                          f'<summary style="cursor:pointer;padding:.8rem .5rem;background:#edf5f5;'
                          f'color:#144752;font-weight:bold;">{escape(title)}</summary><ul>')
            chunks.extend(f'<li style="margin-block:.45rem;"><a href="{escape(route, quote=True)}">'
                          f'{escape(title)}</a></li>' for route, title in matching)
            chunks.append('</ul></details>')
        chunks.append('</section>')
    chunks.append('</nav>')
    return '\n'.join(chunks)
