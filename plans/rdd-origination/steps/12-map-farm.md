---
id: 12-map-farm
status: pending
depends_on: [11-snapshot]
touches:
  - src/los/review/farm.py
  - tests/review/test_farm.py
  - docs/mapping/farm.csv
lane: none
gate: python3 scripts/dev.py test tests/review/test_farm.py
requirements: [R2]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Map ELIG, TERR, LLIM, BRR using native evidence

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use snapshot.py and the released native case definitions for elig terr llim brr. Produce a pure mapper and mapping fragment per assigned group. For each target field give LOS path, party and request, meaning, date and unit conversion, source ID, confidentiality, missing representation and case ID. Do not make conclusions for the reviewer. Match each scenario in regimes.md. Resolve §617.7100 and §617.7200 against actual pins. Preserve the TILA exclusion and unknown applicability for rate review, recipient, written evidence and future meeting cases. Externalize the 180-day designation value. Check processing paths, per-institution planned vs actual notice and complete attribution totals. Keep notice timing policy distinct. Apply those criteria here to factual mapping and expected evidence only. Compliance owns changes to its evaluators.

## Acceptance

For every assigned domain pass complete, changed and incomplete cases through the mapping. Check expected serialized values and absent reasons against independent vectors. Include supported applicability, not only exempt products. Never manufacture missing facts, fill from another request, or read restricted monitoring values.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
