# System test cycle 4: checkpoint A

2026-12-10. This run tests the first corrective phase of the [demo-correctness plan](../../plans/archive/demo-correctness/plan.md). The [generated run](./cycle-4-run.md) records checks and actual results. The [case catalog](../README.md) records what each case expects. The previous [cycle 3 summary](./cycle-3-summary.md) covers the older role pilot.

| Result | Count |
| --- | --- |
| Original cases | 30 passed |
| Checkpoint cases, eight findings and nine decisions | 17 passed |
| Shared synthetic HTTP run | 47 of 47 cases passed, 2,129 calls |
| Strict rule and acceptance identifiers | 147 of 147 done |
| Part I requirements | 189 built and 36 deferred, 225 total |
| Browser walks | 7 role aids and the sample passed |

No expected result of the original 30 cases changed in this checkpoint. The new cases run against the service by HTTP. They do not write directly to its database. They use fictional data and send no external filing.

## Findings closed at this checkpoint

| Finding | Evidence and repair |
| --- | --- |
| Traceability showed some explicit deferrals as built | Five Part I items had both catalog evidence and a deferral. The matrix retains the evidence but reports 028, 077, 162, 168 and 177 as deferred. Part II coverage rules did not change. |
| Adding a structure could record a transient flood obligation | The API initially ran lifecycle callbacks after each fact. With structure kind first, it opened a duty on the row ID before the explicit physical building ID arrived. A non-building could also briefly look like a building. Creation now evaluates the complete initial scope. Later changes still reevaluate, and the tests cover both fact orders. |
| Stale walkthrough excerpts and browser instructions | All eight mismatched excerpts now match current code. Four role walks and their job aids were updated to show actual current evidence. A closing example supplies a fictional hazard determination but leaves its obligation open for the officer to perform and verify. |

The separate browser probe used Tab and Enter as Compliance Specialist and as Examiner. In both roles, the same late Loan Estimate reason led to the exact DL-01 evidence and the same cited [Regulation Z paragraph](https://www.consumerfinance.gov/rules-policy/regulations/1026/19/#e-1-iii-A). A yellow AR-14 reason led to its exact determination. The header rendered a UTC instant as the correct Chicago date and time and distinguished both offsets of the repeated fall hour. The Examiner had no write control on that path.

## Evidence boundaries

- **Valuation revision.** DC-F02 uses the real API to reject an ordinary late waiver and verify the independent HPML copy duty. Controlled appraisal tests prove the narrow clerical-revision case using distinct versions and delivery. The public workflow cannot author the later revision yet. [Deferred valuation revision](../../docs/spec/issues/a16-valuation-revision-authoring.md).
- **Annual HMDA.** DC-F07 records evidence of an external act by year and exercises weekday and weekend calculations without submitting anything. Controlled tests exercise a known DL-32 trigger. No public workflow or daily job produces it. [Deferred annual trigger](../../docs/spec/issues/a16-hmda-reporting-year-event-production.md).
- **Boundary fixtures.** AT-26 controls a contradictory record and missing current coverage separately from public exclusion and locking. AT-29 starts with an already-missed undated DL-28 fixture to prove preservation, not how it became missed. AT-37 uses controlled later source changes to confirm frozen lineage. AT-39 uses real report and notice acts against controlled initial state. These do not imply that the public interface authors those initial states.
- **Human review.** The checks verify the stated synthetic cases and do not establish legal approval, production use, or complete coverage of every branch of each regime.
