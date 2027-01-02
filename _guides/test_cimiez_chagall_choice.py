""" independently dated Chagall museum opening and bus-stop decisions."""
from datetime import date
import unittest
from build import site_manifest
from travel_guides import select

OWNER="nice-cimiez-museums"
MARKERS={
    "en":("it is not a Tuesday substitute", "13:00 to 14:30", "separate stop before Arènes / Musée Matisse"),
    "fr":("il ne remplace donc ni Matisse", "13 h à 14 h 30", "un arrêt distinct qui précède Arènes / Musée Matisse"),
}
FALLBACKS={
    "en":("current opening days and gallery access", "current midday opening and last admission", "current directions for each museum"),
    "fr":("jours d’ouverture actuels et les salles accessibles", "l’ouverture de Chagall à midi et la dernière admission", "itinéraires actuels de l’opérateur urbain"),
}
SOURCES=("https://musees-nationaux-alpesmaritimes.fr/chagall/informations-pratiques",
         "https://autourdemoi.lignesdazur.com/en/schedules/line/05")

class CimiezChagallChoiceTests(unittest.TestCase):
    def test_exact_independent_window_and_existing_museum_calendar(self):
        manifest=site_manifest()
        source=manifest["travel_guides"]["sources"]
        for key in ("cimiez-chagall-visit","cimiez-chagall-bus"):
            self.assertEqual(source[key]["reviewed_on"],"2026-12-29")
            self.assertEqual(source[key]["expires_on"],"2027-01-12")
        for key in ("cimiez-matisse","cimiez-archaeology","cimiez-bus"):
            self.assertEqual(source[key]["reviewed_on"],"2026-12-17")
        for day in ("2026-12-28","2026-12-29","2027-01-01","2027-01-12","2027-01-13"):
            rows,status=select(manifest["travel_guides"],manifest["travel_release"],date.fromisoformat(day),pages_source=False)
            choices={family["id"]:copy for family,copy in rows}
            live="2026-12-29"<=day<="2027-01-12"
            for lang in ("fr","en"):
                html=choices[OWNER][lang]
                heading="Matisse and Chagall: plan the museum stops in order" if lang=="en" else "Matisse et Chagall : organiser les visites dans le bon ordre"
                block=html.split(f"<h2>{heading}</h2>",1)[1].split("</section>",1)[0]
                for marker in MARKERS[lang]:
                    self.assertEqual(marker in block,live,(day,lang,marker))
                for fallback in FALLBACKS[lang]:
                    self.assertEqual(fallback in block,not live,(day,lang,fallback))
                for url in SOURCES:
                    self.assertIn(f'href="{url}"',block)
                self.assertIn("Arènes / Musée Matisse" if day!="2027-01-13" else "https://autourdemoi.lignesdazur.com/en/schedules/line/05",html)
            self.assertEqual(status[OWNER]["current_claims"],(11 if live else 8) if day<="2027-01-12" else 0)
