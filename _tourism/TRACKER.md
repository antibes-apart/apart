# Apart project tracker · Mission C evidence

This branch records the evidence for the Mission C row in the [canonical master plan](https://github.com/antibes-apart/apart/blob/docs/apart-antibes-kickoff/docs/project-brain/MASTER-PLAN.md). Dot owns acceptance and the authoritative status update.

| Item | Evidence |
| --- | --- |
| Status | REVIEW. Awaiting Dot acceptance. |
| Branch and base | `feature/apart-mission-c-tourism-data` from verified Apart `main` at `34b403a32a2dccdf159f692f2252c99636d1339e`. |
| Implementation and review | [`13ef1a03b8aa107e8c8ac1478a2291ca974dc4bc`](https://github.com/antibes-apart/apart/commit/13ef1a03b8aa107e8c8ac1478a2291ca974dc4bc) · [Draft PR #4](https://github.com/antibes-apart/apart/pull/4) against `main`. |
| 17 | Seven entity types with stable identifiers and validated relationships. |
| 18 | Source register records evidence, licence, attribution, cadence and field allowlists. Public observations are distinguished from release-eligible fields. |
| 19 | Working offline snapshot and Insee COG CSV import with optional conditional fetch, cache, retry and pacing. Cloud proxy 403 prevented a live Insee CSV proof. SNCF and Envibus structured sources remain pending. |
| 20 | Field-level dates, confidence and provenance. Names, locale tags and WGS84 longitude/latitude normalize explicitly. |
| 21 | Exact fact duplicates collapse. Conflicts fail. Editorial itinerary selection remains separately attributed. |
| 22 | Explicit date-based omission for stale timetables and opening-hours references, fares, access and addresses. Synthetic checks cover a fresh-to-expired transition and future references. |
| 23 | Allowlisted licensed fields and dependency closure in the eligible projection. Media is rejected. Pages skips the staging directory and the static Git archive excludes it. |
| 24 | Nine-entity repeatable Antibes reference, four eligible entities. One synthetic upstream field change updates the place and its dependent component only. |
| Checks | [Mission note and reproduction](MISSION-C.md). Eleven offline tests, byte-identical replay, exact entity diff and static archive comparison. |
| Production | GitHub Pages API reports legacy Pages built from `main:/`. No branch merge or site deployment. No visual preview was needed for this data-only candidate. |
| Cost | No paid APIs or added spend. Cloud usage cost was unavailable. |
| Next | Dot reviews Mission C. Mission D awaits separate authorization. |
