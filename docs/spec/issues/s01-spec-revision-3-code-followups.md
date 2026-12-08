---
id: s01-spec-revision-3-code-followups
spec_ids: ["DL-30", "AR-18", "G-05", "001", "173"]
kind: improvement
status: deferred
---
## What the specification says

Revision 3 states some targets that the code does not build yet. Each one is marked **[U]** or **[P]** in the specification.

## The problem

The specification and the code differ in these places.

## What this step did

It wrote the targets in the specification. It changed no code.

## Proposed change

Follow-ups for code, one item each:

1. DL-26 and the other duties from a state: open a new duty when a change makes the duty new (for example a new structure as collateral). Tie the act that meets it to that duty. When AR-18 changes between the notice and the score disclosure, do not let an earlier send meet the new row (b02-deadline-rows-once).
2. DL-30: make one row for each credit request. The rows now have the application as the subject (7.2, revision 2).
3. DL-30 and AR-18: give each consumer of the transaction the notice, and meet DL-30 only when each one has it. Support an application with two or more credit requests. First check § 1022.75(c) (d06-score-notices).
4. AR-18: build the notice of § 1022.74(f) for a report with no score (d06-score-notices).
5. N-12 and N-13: add `implements` and `pytest.mark.spec` markers. Then a later revision can add the two IDs to section 8 (d06-score-notices).
6. `DenialReason`: give each key-factor code its HMDA code and its sample form words (d04-scorecard).
7. `credit_narrative` before the decision: record the person who wrote it as the source, not `system_derived` (d04-scorecard).
8. Credit report: add an event type for its receipt (d01-bureau).
9. HMDA register: keep which party is the applicant, and keep the transmittal sheet data as institution data (e05-hmda-lar-file).

## Resolution

Deferred. These items are for the operator to plan as code steps. No code changes in revision 3.
