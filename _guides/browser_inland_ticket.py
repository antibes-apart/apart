"""GET-only current/expired ticket decisions, reciprocal guides and no-send enquiry."""
from pathlib import Path
import shutil,sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_inland_rail_export import NEW

TICKET_URLS=("https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/services-contacts/questions-reponses",
             "https://www.cpzou.fr/boutique-en-ligne/",
             "https://www.cpzou.fr/infos/tarif/",
             "https://www.cpzou.fr/actualites/cp-zou-avec-lignes-dazur/")

def check(browser,origin,width,lang,js,live):
    fr=lang=="fr"
    dest="/"+next(x for x in NEW if x.startswith("fr/")==fr)
    peer="/fr/guides/cote-azur-sans-voiture-ter.html" if fr else "/guides/french-riviera-without-car-ter.html"
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page();page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        guide_link(page,peer).press("Enter");page.wait_for_url(origin+peer)
        page.locator(f'main a[href="{dest}"]').press("Enter");page.wait_for_url(origin+dest)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+dest)
        for alt in NEW:
            locale="fr" if alt.startswith("fr/") else "en"
            expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+alt)
        section=page.locator("main section").filter(has=page.get_by_role("heading",name="Billets et tarifs : choisir le bon exploitant" if fr else "Tickets and fares: use the right operator",exact=True))
        expect(section).to_have_count(1)
        body=section.inner_text()
        for en, french in (("station ticket machines","distributeurs en gare SNCF"),
                            ("individual journey tickets","billets unitaires"),
                            ("CP fare calculator for your actual stations","calculateur tarifaire CP pour vos gares réelles"),
                            ("by the conductor aboard its regular trains","auprès du chef de train à bord de ses trains réguliers")):
            assert ((french if fr else en) in body)==live
        if not live:
            assert ("modalités actuelles d’achat et de validation SNCF" if fr else "current SNCF ticket purchase and validation rules") in body
        for url in TICKET_URLS:
            expect(section.locator(f'a[href="{url}"]')).to_have_count(1)
        museums=page.locator("main section").filter(has=page.get_by_role("heading",name="Breil ou Tende : choisir une visite de musée adaptée" if fr else "Breil or Tende: choose a museum stop that actually fits",exact=True))
        expect(museums).to_have_count(1)
        for url in ("https://traindesmerveilles.info/fr/ecomusee","https://museedesmerveilles.departement06.fr/informations-pratiques","https://museedesmerveilles.departement06.fr/tarifs-et-services"):
            expect(museums.locator(f'a[href="{url}"]')).to_have_count(1)
        for en,french in (("2026 season through October","saison 2026 jusqu’en octobre"),("regular Tuesday closure","fermeture habituelle le mardi"),("free self-guided","visites libres gratuites"),("children aged 4–10","enfants de 4 à 10 ans")):
            assert ((french if fr else en) in museums.inner_text())==live
        if not live:
            assert ("Vérifiez les horaires actuels" if fr else "Check the Tende museum’s current hours") in museums.inner_text()
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.locator(f'main a[href="{peer}"]').press("Enter");page.wait_for_url(origin+peer)
        page.locator(f'main a[href="{dest}"]').press("Enter");page.wait_for_url(origin+dest)
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if fr else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory=Path(raw)
            with serve(directory) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            check(browser,origin,width,lang,js,directory.name=="holiday")
                            print(f"{directory.name}: {width}px {lang} js={js} GET-only passed")
        browser.close()
