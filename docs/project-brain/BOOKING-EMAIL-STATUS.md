# Booking enquiry delivery tracker

## Initial delivery review (historical)

**REVIEW · feature/apart-enquiry-email.** Production delivery is the priority follow-on to Missions A and B. The [implementation and owner launch checklist](BOOKING-EMAIL.md) cover the separate Cloudflare Worker, authenticated synthetic inbox smoke test through Workers Builds, explicit frontend activation and rollback.

- Live baseline at handoff is the approved static-only release `34b403a32a2dccdf159f692f2252c99636d1339e`. The reusable source is Mission B `f4bc99f7641be3bf8c6edc9bc48590e8751beabd`.
- Checks cover Worker entry point with injected bindings, rate limits, secret and exact-payload gates, provider refusal and unavailable outcomes, bilingual desktop/mobile form, keyboard/contact fallbacks, checked static artifacts and Wrangler dry-run packaging.
- Awaiting owner verification of the existing destination, sending-domain settings, staged Workers Builds deployment, Gmail delivery, and separate release approval. Cloudflare account access, email sending, merge and deployment were outside this run.
- [Tourism PR #4](https://github.com/antibes-apart/apart/pull/4) remains independent.

## Required name and a maximum of five guests

**REVIEW · `feature/apart-enquiry-party-name`.** The owner confirmed receipt of the previous test. This change is based on the connected Worker source `b91fade6ce090904109bae11a5dcd0d452971735` and the public frontend release `9185f9924f160853869a73121ff612f930571866`. Test coverage uses injected email bindings and synthetic browser responses.

- Both languages ask for one full name and an estimated party size from 1 to 5. The server requires a nonblank, single-line name of up to 100 browser input units (UTF-16), and keeps supported Unicode spelling, apostrophes and hyphens. A valid name goes in the plaintext body and the bilingual privacy notice names this collection. The existing route, fixed email recipient, direct email and WhatsApp links stay in place.
- The final config is strict. The separate transition config still enforces the five-person limit, while accepting a request that omits the name field entirely. It rejects blank or invalid names when the field is present.
- [Release sequence and exact static file list](BOOKING-EMAIL.md#release-update-required-name-and-a-maximum-of-five-guests)
