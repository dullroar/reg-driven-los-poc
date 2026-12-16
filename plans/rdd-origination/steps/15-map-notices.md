---
id: 15-map-notices
status: done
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
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:11:18Z"
evidence: gate passed 2026-12-16 at tree 81f2ef300ba2 (driver-verified)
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

### Resolution directives · 2026-12-16

Apply Section 7.1 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- Sealed Foundation 1.1 omits ECOA valuation-copy wire fields (standing `12 CFR § 1002.14` authority from `2014-01-18` `ongoing` is resolved in Section 1), carries date-only E-SIGN withdrawal without same-day timestamps, and defers VMI `application_date` to optional wire 1.2. Do NOT block waiting for wire 1.2 or unmodeled wire fields.
- Verified N-01 decision/recipient scoping, per-consumer FCRA receipts, E-SIGN electronic notice/withdrawal handling, and restricted monitoring/score isolation satisfy R2 on Foundation 1.1.
- Confirm the unchanged header gate (`tests/review/test_notices.py`) passes cleanly on the current tree, verify `docs/mapping/notices.csv` documents mapped fields and withheld boundaries, and mark `15-map-notices` `done`.

## Closure evidence

The unchanged notices gate passed 9 tests. The supplementary ECOA mapping suite passed 7 tests. The mapping CSV records decision-bound N-01 recipients, per-consumer receipt, withdrawal date scope, and the withheld valuation-copy, same-day withdrawal and VMI 1.2 fields.
