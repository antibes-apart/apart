"""GET-only existing Menton base → Ventimiglia market → enquiry, with dated fallback."""
from pathlib import Path
import shutil,sys
from playwright.sync_api import expect,sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import ORIGIN
from verify_ventimiglia_export import NEW
from verify_ventimiglia_market_hours_export import URLS

BASE={'en':'/guides/antibes-vs-menton-where-to-stay.html','fr':'/fr/guides/antibes-ou-menton-ou-loger.html'}
def check(browser,origin,width,lang,js,label):
    fr=lang=='fr'; dest='/'+next(x for x in NEW if x.startswith('fr/')==fr)
    live=label in ('holiday','holiday-ended'); holiday=label=='holiday'
    with browser.new_context(viewport={'width':width,'height':780},java_script_enabled=js,
                             is_mobile=width<500,has_touch=width<500,service_workers='block') as ctxt:
        ctxt.route('**/*',lambda route:route.continue_() if route.request.method=='GET' and route.request.url.startswith(origin+'/') else route.abort())
        page=ctxt.new_page();page.set_default_timeout(5000)
        assert page.goto(origin+'/about.html').status==200
        guide_link(page,BASE[lang]).press('Enter');page.wait_for_url(origin+BASE[lang])
        page.locator(f'main a[href="{dest}"]').press('Enter');page.wait_for_url(origin+dest)
        expect(page.locator('link[rel="canonical"]')).to_have_attribute('href',ORIGIN+dest)
        for path in NEW:
            alt='fr' if path.startswith('fr/') else 'en'
            expect(page.locator(f'link[hreflang="{alt}"]')).to_have_attribute('href',ORIGIN+'/'+path)
        body=page.locator('main').inner_text()
        for marker in ('Passeggiata Felice Cavallotti','Piazza della Libertà', '8 h à 16 h' if fr else '08:00–16:00','8 h à 17 h' if fr else '08:00–17:00'):
            assert (marker in body)==live
        assert (('25 décembre 2026' if fr else '25 December 2026') in body)==holiday
        if not live:assert ('horaires de vente' if fr else 'current selling hours') in body
        for url in URLS:expect(page.locator(f'main a[href*="{url}"]')).to_have_count(1)
        assert page.locator('main').evaluate('el => el.scrollWidth <= el.clientWidth')
        page.locator('main .enquiry-cta a').press('Enter')
        page.wait_for_url(origin+'/contact.html'+('?lang=fr' if fr else '')+'#enquiry')
        expect(page.locator('#enquiry')).to_have_count(1)

if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        for raw in sys.argv[1:]:
            directory=Path(raw)
            with serve(directory) as origin:
                for width in (320,390,1280):
                    for lang in ('fr','en'):
                        for js in (False,True):
                            check(browser,origin,width,lang,js,directory.name)
                            print(f'{directory.name}: {width}px {lang} js={js} GET-only passed')
        browser.close()
