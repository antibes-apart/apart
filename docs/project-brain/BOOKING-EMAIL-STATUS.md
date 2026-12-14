# Booking enquiry delivery tracker

**REVIEW · feature/apart-enquiry-email.** Production delivery is the priority follow-on to Missions A and B. The [implementation and owner launch checklist](BOOKING-EMAIL.md) cover the separate Cloudflare Worker, authenticated synthetic inbox smoke test through Workers Builds, explicit frontend activation and rollback.

- Live baseline at handoff is the approved static-only release `34b403a32a2dccdf159f692f2252c99636d1339e`. The reusable source is Mission B `f4bc99f7641be3bf8c6edc9bc48590e8751beabd`.
- Checks cover Worker entry point with injected bindings, rate limits, secret and exact-payload gates, provider refusal and unavailable outcomes, bilingual desktop/mobile form, keyboard/contact fallbacks, checked static artifacts and Wrangler dry-run packaging.
- Awaiting owner verification of the existing destination, sending-domain settings, staged Workers Builds deployment, Gmail delivery, and separate release approval. Cloudflare account access, email sending, merge and deployment were outside this run.
- [Tourism PR #4](https://github.com/antibes-apart/apart/pull/4) remains independent.
