"""Read-only before/after funnel paths and local-only diagnostic samples."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import expect, sync_playwright
from browser_checks import serve
from browser_guide_discovery import guide_link
from build import site_manifest
from stay_decisions import SUPPORT

SITE=site_manifest()
CFG=SITE["stay_decisions"]
ROUTES={
 **SITE["travel_release"]["routes"],
 "public-beach-comparison":{"en":"/guides/antibes-public-beach-facilities.html","fr":"/fr/guides/plages-publiques-antibes-equipements.html"},
 "antibes-car-free":{"en":"/guides/antibes-without-car.html","fr":"/fr/guides/antibes-sans-voiture.html"},
 "nice-airport-antibes-train":{"en":"/guides/nice-airport-to-antibes-by-train.html","fr":"/fr/guides/aeroport-nice-antibes-en-train.html"},
}

LAB = """() => ({
    lcp_ms: [...performance.getEntriesByName('apart-funnel-lcp')].at(-1)?.startTime ?? null,
    viewport_px: document.documentElement.clientWidth, document_px: document.documentElement.scrollWidth
})"""
OBSERVE = """try {
    new PerformanceObserver(entries => {
        for (const e of entries.getEntries()) performance.mark('apart-funnel-lcp',{startTime:e.startTime});
    }).observe({type:'largest-contentful-paint',buffered:true});
} catch (_) {}"""

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
    checks=0
    for phase, root in zip(("before","preview","after"),sys.argv[1:]):
        old=phase=="before"
        with serve(Path(root)) as origin:
            groups=((320,False),(390,True)) if old else ((320,False),(390,True),(1280,False),(1280,True))
            modules=[m for m in CFG["modules"] if not old or m["owner"] in {"public-beach-comparison","antibes-car-free"}]
            cases=[(l,v["route"],"decision") for d in CFG["pages"] for l,v in d["locales"].items()]+[
                   (l,p,"module") for m in modules for l,p in ROUTES[m["owner"]].items()]
            for width, js in groups:
                with browser.new_context(viewport={"width":width,"height":780}, java_script_enabled=js,
                                         service_workers="block") as ctxt:
                    def get_only(route):
                        req=route.request
                        assert req.method=="GET" and "/api/enquiry" not in req.url
                        route.continue_() if req.url.startswith(origin+"/") else route.abort()
                    ctxt.route("**/*", get_only)
                    if js:
                        ctxt.add_init_script(OBSERVE)
                    for lang,path,kind in cases:
                        page=ctxt.new_page()
                        planner,_,inquiry,_=SUPPORT[lang]
                        page.goto(origin+"/about.html")
                        guide_link(page,path).press("Enter")
                        page.wait_for_url(origin+path)
                        expect(page.locator("html")).to_have_attribute("lang",lang)
                        if js and width==390 and kind=="decision" and phase!="preview":
                            page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
                            print(f"LOCAL-LAB {phase} {path}: {page.evaluate(LAB)}",flush=True)
                        main=page.locator("main")
                        assert main.evaluate("el => el.scrollWidth <= el.clientWidth")
                        if kind=="decision":
                            if old:
                                expect(main.locator(".stay-questions")).to_have_count(0)
                                page.locator("main .enquiry-cta a").press("Enter")
                            else:
                                breadcrumb=main.locator(".stay-breadcrumb")
                                expect(breadcrumb.locator('[aria-current="page"]')).to_have_count(1)
                                block=main.locator(".stay-questions")
                                expect(block.locator("dt")).to_have_count(2)
                                block.locator('a[href="/"]').press("Enter")
                                page.wait_for_url(origin+"/")
                                expect(page.locator(".facilities-section")).to_have_count(1)
                                page.go_back()
                                block.locator(f'a[href="{planner}"]').press("Enter")
                                page.wait_for_url(origin+planner)
                                page.go_back()
                                page.locator("main .enquiry-cta a").press("Enter")
                        else:
                            block=main.locator(".stay-planning")
                            expect(block.locator(f'a[href="{inquiry}"]')).to_have_count(1)
                            expect(block.locator('a[href="/"]')).to_have_count(0 if old else 1)
                            if not old:
                                block.locator('a[href="/"]').press("Enter")
                                page.wait_for_url(origin+"/")
                                expect(page.locator(".facilities-section")).to_have_count(1)
                                page.go_back()
                            block.locator(f'a[href="{planner}"]').press("Enter")
                            page.wait_for_url(origin+planner)
                            page.go_back()
                            block.locator(f'a[href="{inquiry}"]').press("Enter")
                        page.wait_for_url(origin+inquiry)
                        expect(page.locator("#enquiry")).to_have_count(1)
                        if js:
                            expect(page.locator(f'#enquiry-form [lang="{lang}"] form')).to_be_visible()
                        page.close()
                        checks+=1
    print(f"{checks} property / planning → existing inquiry journeys against baseline and candidate, no submission.")
