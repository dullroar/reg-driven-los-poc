---
id: 15-map-notices
status: pending
depends_on: [11-snapshot]
touches:
  - src/los/review/notices.py
  - src/los/review/ecoa.py
  - tests/review/test_ecoa_mapping.py
  - tests/review/test_notices.py
  - docs/mapping/notices.csv
lane: none
gate: python3 scripts/dev.py test tests/review/test_notices.py
requirements: [R2]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Map ECOA, FCRA, ESIGN, VMI using native evidence

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use snapshot.py and the released native case definitions for ecoa fcra esign vmi. Produce a pure mapper and mapping fragment per assigned group. For each target field give LOS path, party and request, meaning, date and unit conversion, source ID, confidentiality, missing representation and case ID. Do not make conclusions for the reviewer. Match each scenario in regimes.md. Pin through the release before adding §1002.14 requirements and quotes. Implement first-lien scope, later discovery, notice, prompt copies by version, applicable business days, waiver timing, nonconsummation and electronic consent. Respect missing, not due and actual non-delivery. Preserve the independent HPML clock. Cover action, counteroffer, individual score and inquiry paths. Keep unsupported person-level monitoring limited. Apply those criteria here to factual mapping and expected evidence only. Compliance owns changes to its evaluators.

## Acceptance

For every assigned domain pass complete, changed and incomplete cases through the mapping. Check expected serialized values and absent reasons against independent vectors. Include supported applicability, not only exempt products. Never manufacture missing facts, fill from another request, or read restricted monitoring values.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The plan lead added the routed ECOA reader and its existing fixtures to
the scope. An original N-01 now needs the dated decision, a matching
stored and written send, and a common send event for the required
recipients. A notice linked to a different decision or an incomplete
recipient set does not supply an action communication date. The combined
counteroffer proof still uses its separate path and content checks.

The exact gate passed 9 tests at `5d27a848`. Lint and 63 supplementary
tests passed. The tests cover actual and presumed FCRA receipt per
consumer, a recorded electronic notice and withdrawal, and a scoped
VMI dwelling case. Protected scores and monitoring answers do not
appear in the review payload.

Full mapping acceptance remains open. The sealed 1.1 ECOA case has no
valuation-copy fields. The pinned source records acquisition and digest.
Its issue and legal effective dates remain unknown in the release.
The wire carries E-SIGN withdrawal dates, with no same-day order from
those dates alone. VMI receipt and purchase fields and the remaining
FCRA notice paths lack proof within this mapped scope. Resume with
applicable-reader evidence and run the unchanged notices gate.
