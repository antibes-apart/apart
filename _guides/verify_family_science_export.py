"""One bilingual regional family nature and science decision, eight precise existing guide links."""
from pathlib import Path
import re
import sys
from verify_travel_export import files,sitemap,split_about
from build import ORIGIN, site_manifest, parse_date
from travel_guides import render_claim, read_sources

NEW={'fr/guides/cote-azur-famille-nature-sciences.html', 'guides/french-riviera-family-nature-science.html'}
LINKS={'fr/guides/cote-azur-sans-voiture-ter.html', 'guides/antibes-with-toddlers.html', 'fr/guides/excursion-monaco-rocher-depuis-antibes.html', 'fr/guides/antibes-avec-enfants-en-bas-age.html', 'fr/guides/antibes-quand-il-pleut.html', 'guides/french-riviera-without-car-ter.html', 'guides/day-trip-monaco-old-town-from-antibes.html', 'guides/antibes-rainy-day.html'}
MONACO={"en":"guides/day-trip-monaco-old-town-from-antibes.html","fr":"fr/guides/excursion-monaco-rocher-depuis-antibes.html"}
OLD_CLAIM={
    "source":"rocher-oceano",
    "text":{"en":"Choose the Oceanographic Museum for the aquariums and marine exhibits. Check the museum’s own calendar before committing to the trip.","fr":"Choisissez le Musée océanographique pour les aquariums et les expositions sur la mer. Vérifiez le calendrier du musée avant de prévoir la sortie."},
    "fallback":{"en":"Check the museum’s current calendar and admission.","fr":"Vérifiez le calendrier et les modalités d’entrée du musée."}
}

def verify(before,after):
    a,b=files(before),files(after)
    assert b.keys()-a.keys()==NEW and not a.keys()-b.keys()
    assert {key for key in a if a[key]!=b[key]}==LINKS|{"about.html","sitemap.xml"}
    old,new=sitemap(a["sitemap.xml"]),sitemap(b["sitemap.xml"])
    assert (len(old),len(new))==(175,177)
    assert new-old=={ORIGIN+"/"+x for x in NEW} and not old-new
    start,end,old_nav=split_about(a["about.html"])
    start2,end2,new_nav=split_about(b["about.html"])
    assert (start,end)==(start2,end2)
    assert new_nav-old_nav=={"/"+x:1 for x in NEW} and not old_nav-new_nav
    for route in LINKS:
        dst=next(x for x in NEW if x.startswith("fr/")==route.startswith("fr/"))
        assert b[route].count(f'href="/{dst}"'.encode())==1
        stripped,count=re.subn(rb'<p class="trip-option"><a href="/'+dst.encode()+rb'">[^<]+</a></p>',b"",b[route])
        assert count==1,route
        if route in MONACO.values():
            locale=next(lang for lang,p in MONACO.items() if p==route)
            raw=site_manifest()["travel_guides"]
            sources=read_sources(raw["sources"])
            new_claim=raw["guides"]["monaco-rocher-visits"]["sections"][0]["claims"][0]
            current=render_claim(new_claim,sources,locale,parse_date("2026-12-22"),True).encode()
            old=render_claim(OLD_CLAIM,sources,locale,parse_date("2026-12-22"),True).encode()
            assert stripped.count(current)==1,route
            stripped=stripped.replace(current,old)
        assert stripped==a[route],route
        assert b[dst].count(f'href="/{route}"'.encode())==1
    print("175→177 canonicals, 8 exact reciprocal guide links, exact Monaco claim replacement, About and sitemap only.")

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
