"""Offline dated-travel source review queue; never fetch or renew evidence.

Scope: selected public travel guides, their profile evidence, museum admissions
and accessibility handovers. Other editorial/annual/winter/tourism evidence
lanes are not silently included or claimed to be reviewed by this report.
"""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build, eligible_data, parse_date, site_manifest
from pipeline import check
from travel_guides import claim_window, read_sources

SCOPE=("travel_guides","museum_admission","accessibility_handover")

def classify(source, claim, as_of, lead_days):
    """Match the renderer's inclusive window; unknown never means current."""
    if source is None:
        return {"source_reviewed_on":None,"source_expires_on":None,"claim_through":claim.get("through"),
                "effective_expires_on":None,"effective_expiry_basis":"unknown","days_until_expiry":None,"state":"unknown","attention":"investigate"}
    effective=claim_window(claim,source)
    days=(effective.expires_on-as_of).days
    state=("future" if as_of<effective.reviewed_on else "stale" if as_of>effective.expires_on else "current")
    basis=("claim_through" if "through" in claim and parse_date(claim["through"]) <= source.expires_on else "source_review")
    # Explicit event/claim dates ending are not a reason to automatically renew
    # a historically bounded fact. The row remains stale and inspectable.
    attention=("upcoming" if state=="current" and days<=lead_days else
               "historical_scope_ended" if state=="stale" and basis=="claim_through" else
               "review_now" if state=="stale" else "not_yet_effective" if state=="future" else "none")
    return {"source_reviewed_on":source.reviewed_on.isoformat(),"source_expires_on":source.expires_on.isoformat(),
            "claim_through":claim.get("through"),"effective_expires_on":effective.expires_on.isoformat(),"effective_expiry_basis":basis,
            "days_until_expiry":days,"state":state,"attention":attention}

def rows_for(manifest, selected, as_of, lead_days):
    """Enumerate actual selected canonical owners, never inactive reserves."""
    check(0<=lead_days<=90,"Invalid review lead window")
    owners={family["id"]:family for family in selected}
    rows=[]
    def record(registry, owner, context, claim, sources):
        if owner not in owners:
            return
        family=owners[owner]
        source=sources.get(claim.get("source"))
        state=classify(source,claim,as_of,lead_days)
        rows.append({"registry":registry,"owner":owner,"context":context,"source_id":claim.get("source"),
                     "source_url":source.url if source else None,"publisher":source.publisher if source else None,
                     "routes":{lang:entry["route"] for lang,entry in family["locales"].items()},
                     "fallback_kind":"withdraw" if claim.get("withdraw") else "fallback" if "fallback" in claim else "unknown",
                     **state})
    raw=manifest["travel_guides"]
    sources=read_sources(raw["sources"])
    for owner,guide in sorted(raw["guides"].items()):
        if owner not in owners:continue
        for index,section in enumerate(guide["sections"],1):
            for number,claim in enumerate(section["claims"],1):
                record("travel_guides",owner,f"section-{index}/claim-{number}",claim,sources)
        for number,claim in enumerate(guide.get("profile",{}).get("evidence",[]),1):
            record("travel_guides",owner,f"profile/claim-{number}",claim,sources)
    for registry in SCOPE[1:]:
        raw=manifest.get(registry)
        if not raw:continue
        sources=read_sources(raw["sources"])
        for module in raw["modules"]:
            for number,claim in enumerate(module["claims"],1):
                record(registry,module["owner"],f"claim-{number}",claim,sources)
            for number,claim in enumerate(module.get("calendar",{}).get("claims",[]),1):
                record(registry,module["owner"],f"calendar/claim-{number}",claim,sources)
    return sorted(rows,key=lambda row:(row["effective_expires_on"] or "",row["registry"],row["owner"],row["context"]))

def report(as_of, lead_days=21):
    manifest=site_manifest()
    selected=[]
    # Validate exactly the same release selection and source claims as the generator.
    # This temporary export is never published and never edits the repository.
    with TemporaryDirectory() as work:
        status=build(Path(work)/"release",manifest,eligible_data(as_of),release_requested=True,render_pages=True,inventory=selected)
    rows=rows_for(manifest,selected,as_of,lead_days)
    # A missing dated claim must fail closed instead of silently appearing current.
    expected={}
    for owner,entry in status.items():
        if isinstance(entry,dict) and owner in manifest["travel_guides"]["guides"] and "current_claims" in entry:
            expected[("travel_guides",owner)]=entry["current_claims"]
    for registry in SCOPE[1:]:
        for owner,entry in status.get(registry,{}).items():
            expected[(registry,owner)]=entry["current_claims"]
    actual=Counter((row["registry"],row["owner"]) for row in rows if row["state"]=="current")
    check(all(actual[key]==value for key,value in expected.items()) and not (set(actual)-set(expected)),
          "Review queue does not reconcile to release renderer")
    counts=Counter(row["state"] for row in rows)
    windows=Counter(row["effective_expires_on"] or "unknown" for row in rows)
    owners={row["owner"] for row in rows}
    return {"version":1,"as_of":as_of.isoformat(),"lead_days":lead_days,"scope":list(SCOPE),
            "excluded_scope":["annual/festive/winter/cannes events","tourism observations and beach source records",
                              "undated static editorial or property facts","pricing/booking/inquiry"],
            "release_selection_validated":True,"selected_family_count":len(selected),
            "reviewed_scope_owner_count":len(owners),"claim_count":len(rows),
            "state_counts":{k:counts[k] for k in ("current","stale","future","unknown")},
            "effective_expiry_counts":dict(sorted(windows.items())),
            "review_attention_count":sum(row["attention"] in ("review_now","upcoming","investigate") for row in rows),
            "rows":rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of",required=True,type=parse_date)
    parser.add_argument("--lead-days",type=int,default=21)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    payload=report(args.as_of,args.lead_days)
    args.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n")
    print(f"{payload['claim_count']} claim occurrences, {payload['reviewed_scope_owner_count']} owners; {payload['state_counts']}; {payload['review_attention_count']} attention items.")

if __name__=="__main__":
    main()
