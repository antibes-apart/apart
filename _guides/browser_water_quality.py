"""GET-only browser checks for the existing bilingual beach comparison."""
from pathlib import Path
import sys
import shutil

from browser_checks import serve
from browser_guide_discovery import guide_link
from playwright.sync_api import sync_playwright,expect
from build import ORIGIN
from stay_decisions import SUPPORT
routes={'en':'/guides/antibes-sand-or-pebble-beaches.html','fr':'/fr/guides/plages-antibes-sable-ou-galets.html'}
markers={'en':'not a same-day swimming clearance','fr':'ne vaut pas autorisation de baignade le jour même'}
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    n=0
    for root in sys.argv[1:]:
        with serve(Path(root)) as origin:
            for width in (320,390,1280):
                for lang in routes:
                    for js in (False,True):
                        with browser.new_context(viewport={"width":width,"height":780},java_script_enabled=js,service_workers='block') as ctxt:
                            ctxt.route('**/*',lambda route:route.continue_() if route.request.method=='GET' and route.request.url.startswith(origin+"/") else route.abort())
                            p=ctxt.new_page()
                            assert p.goto(origin+'/about.html').status==200
                            guide_link(p,routes[lang]).press('Enter')
                            p.wait_for_url(origin+routes[lang])
                            expect(p.locator('link[rel="canonical"]')).to_have_attribute('href',ORIGIN+routes[lang])
                            block=p.locator('.beach-decision')
                            expect(block).to_contain_text(markers[lang])
                            for fragment in ('homeMap.do','des-eaux-de-baignade-de-grande-qualite','tres-belle-saison-pour-nos-eaux-de-baignade'):
                                expect(block.locator(f'a[href*="{fragment}"]')).to_have_count(1)
                            expect(block.locator('article')).to_have_count(4)
                            assert block.evaluate('el => el.scrollWidth <= el.clientWidth')
                            other='fr' if lang=='en' else 'en'
                            p.locator(f'main a[lang="{other}"]').press('Enter')
                            p.wait_for_url(origin+routes[other])
                            expect(p.locator('.beach-decision')).to_contain_text(markers[other])
                            _,_,inquiry,_=SUPPORT[other]
                            p.locator(f'main .beach-decision a[href="{inquiry}"]').press('Enter')
                            p.wait_for_url(origin+inquiry)
                            expect(p.locator('#enquiry')).to_have_count(1)
                            n+=1
                            print(root, width,lang,js,'PASS',flush=True)
    print(n,'browser journeys passed')
