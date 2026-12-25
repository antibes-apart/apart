"""Actual browser journeys for geographic orientation and boat ticket planning."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_regional_route_boat_export import WEEK,BOAT
from verify_boat_trip_export import LINKS

MAP="https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/se-deplacer/carte-reseau"
LINES="https://www.ter.sncf.com/sud-provence-alpes-cote-d-azur/zou-cote-d-azur"
FAQ="https://www.trans-cote-azur.com/faq/"
CONDITIONS="https://www.trans-cote-azur.com/conditions-generales-de-vente/"
ORIENTATION={"en":"Cannes is west of Antibes","fr":"Cannes se trouve à l’ouest d’Antibes"}
TICKET={"en":"individual Cannes–Sainte-Marguerite ferry ticket","fr":"billet individuel"}
FALLBACK={"en":"Check whether your chosen boat needs a reservation","fr":"Vérifiez si le bateau choisi nécessite une réservation"}
QUAY={"en":"Quai Lunel","fr":"quai Lunel"}

def check(browser,origin,width,lang,js,active):
    with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers="block") as ctxt:
        ctxt.route("**/*",lambda route:route.continue_() if route.request.method=="GET" and route.request.url.startswith(origin+"/") else route.abort())
        page=ctxt.new_page()
        page.set_default_timeout(5000)
        other="fr" if lang=="en" else "en"
        for pair in (WEEK,BOAT):
            target="/"+pair[lang]
            assert page.goto(origin+"/about.html").status==200
            guide_link(page,target).press("Enter")
            page.wait_for_url(origin+target)
            expect(page.locator('link[rel="canonical"]')).to_have_attribute("href",ORIGIN+target)
            for locale,route in pair.items():
                expect(page.locator(f'link[hreflang="{locale}"]')).to_have_attribute("href",ORIGIN+"/"+route)
            expect(page.locator("html")).to_have_attribute("lang",lang)
            assert page.locator(".contact-dock-page").evaluate("el => el.scrollWidth <= el.clientWidth")
            if pair==WEEK:
                expect(page.locator("main")).to_contain_text(ORIENTATION[lang])
                expect(page.locator("main .stay-day")).to_have_count(7)
                expect(page.locator("main .stay-swaps")).to_have_count(2)
                for url in (MAP,LINES):
                    expect(page.locator(f'main a[href="{url}"]')).to_have_count(1)
                page.locator("main .stay-regional a").press("Enter")
                expect(page.locator("html")).to_have_attribute("lang",lang)
                page.go_back()
            else:
                for url in (FAQ,CONDITIONS):
                    expect(page.locator(f'main a[href="{url}"]')).to_have_count(1)
                if active:
                    expect(page.locator("main")).to_contain_text(TICKET[lang])
                    expect(page.locator("main")).to_contain_text(QUAY[lang])
                    expect(page.locator("main")).not_to_contain_text(FALLBACK[lang])
                else:
                    expect(page.locator("main")).not_to_contain_text(TICKET[lang])
                    expect(page.locator("main")).not_to_contain_text(QUAY[lang])
                    expect(page.locator("main")).to_contain_text(FALLBACK[lang])
                for peer in LINKS:
                    if peer.startswith("fr/")!=(lang=="fr"): continue
                    page.locator(f'main a[href="/{peer}"]').press("Enter")
                    page.wait_for_url(origin+"/"+peer)
                    page.locator(f'main a[href="{target}"]').press("Enter")
                    page.wait_for_url(origin+target)
            page.locator(f'main a[lang="{other}"]').press("Enter")
            page.wait_for_url(origin+"/"+pair[other])
            page.locator(f'main a[lang="{lang}"]').press("Enter")
            page.wait_for_url(origin+target)
            page.locator("main .enquiry-cta a").press("Enter")
            page.wait_for_url(origin+"/contact.html"+("?lang=fr" if lang=="fr" else "")+"#enquiry")
            expect(page.locator("#enquiry")).to_have_count(1)

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
        count=0
        for directory in sys.argv[1:]:
            with serve(Path(directory)) as origin:
                for width in (320,390,1280):
                    for lang in ("fr","en"):
                        for js in (False,True):
                            check(browser,origin,width,lang,js,Path(directory).name=="holiday")
                            count+=2
                            print(f"{Path(directory).name} {lang} {width}px JS={js}: both journeys passed")
        print(f"{count} actual browser journeys passed.")
        browser.close()
