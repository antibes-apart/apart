"""Real GET-only localized journeys with current, future and expired evidence."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from test_ticket_boarding import PAGES
from build import ORIGIN

HEADINGS={"en":"Check tickets for each traveller and each boarding",
          "fr":"Vérifier le titre de chaque voyageur et chaque montée"}
FACTS={"en":("under-18s travelling with an adult","printed travel date and direction",
             "midnight on the day of first validation","validation when boarding each bus"),
       "fr":("moins de 18 ans accompagnés d’un adulte","date de voyage et le sens indiqués",
             "minuit le jour de la première validation","validation à chaque montée dans un bus")}
FALLBACK={"en":("Check the current tourist-pass age categories","Verify the single-trip rail ticket",
                "Check the current local Envibus child","Check the current boarding and transfer"),
          "fr":("Vérifiez les catégories d’âge du pass touristique actuel","Vérifiez la date, le sens",
                "Vérifiez les conditions actuelles des titres enfant","Vérifiez les consignes actuelles de validation")}
LINKS=("https://www.ter.sncf.com/sud-provence-alpes-cote-azur/tarifs-cartes/bons-plans/pass-sudazur-explore",
       "https://www.ter.sncf.com/sud-provence-alpes-cote-azur/tarifs-cartes/billets/billet-1voyage-zou",
       "https://www.envibus.fr/acheter-un-titre/gamme-tarifaire",
       "https://www.envibus.fr/acheter-un-titre/validation-et-contravention")

def check(browser,origin,width,lang,live,use_js):
    path=PAGES[lang]
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=use_js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET"
                   and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        assert page.goto(origin+"/about.html").status==200
        link=guide_link(page,path)
        expect(link).to_be_visible()
        link.press("Enter")
        page.wait_for_url(origin+path)
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+path)
        for loc,alt in PAGES.items():
            expect(page.locator(f'link[hreflang="{loc}"]')).to_have_attribute("href",ORIGIN+alt)
        section=page.locator("main section").filter(has=page.get_by_role("heading",name=HEADINGS[lang],exact=True))
        expect(section).to_have_count(1)
        body=section.inner_text()
        for fact in FACTS[lang]:
            assert (fact in body)==live,(lang,fact,live)
        for fallback in FALLBACK[lang]:
            assert (fallback in body)!=live,(lang,fallback,live)
        for ref in LINKS:
            expect(section.locator(f'a[href="{ref}"]')).to_have_count(1)
        assert page.locator("main").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.locator("main .enquiry-cta a").press("Enter")
        page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
        expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        for raw in sys.argv[1:]:
            directory=Path(raw)
            with serve(directory) as origin:
                for width in (320,390,1280):
                    for lang in PAGES:
                        for js in (False,True):
                            check(browser,origin,width,lang,directory.name=="holiday",js)
                            print(f"{directory.name}: {width}px {lang} js={js} GET-only passed")
        browser.close()
