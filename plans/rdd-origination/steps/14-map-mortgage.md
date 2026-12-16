---
id: 14-map-mortgage
status: done
depends_on: [11-snapshot]
touches:
  - src/los/review/mortgage.py
  - src/los/review/atr.py
  - tests/review/test_mortgage.py
  - docs/mapping/mortgage.csv
lane: none
gate: python3 scripts/dev.py test tests/review/test_mortgage.py
requirements: [R2]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:11:07Z"
evidence: gate passed 2026-12-16 at tree a3d671877031 (driver-verified)
---

# Map HPML, ATR, TRID using native evidence

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use snapshot.py and the released native case definitions for hpml atr trid. Produce a pure mapper and mapping fragment per assigned group. For each target field give LOS path, party and request, meaning, date and unit conversion, source ID, confidentiality, missing representation and case ID. Do not make conclusions for the reviewer. Match each scenario in regimes.md. Run the two HPML probes. Use applicable limit evidence above the baseline and require a source. Apply each dated adjustment separately. Keep a missing year unresolved. Check later appraisal trigger, delivery vs receipt, abandoned loan, statutory/public and office calendars. Remove hardcoded ATR month and spread defaults. Keep small-creditor portfolio scope distinct from general QM. Apply those criteria here to factual mapping and expected evidence only. Compliance owns changes to its evaluators.

## Acceptance

For every assigned domain pass complete, changed and incomplete cases through the mapping. Check expected serialized values and absent reasons against independent vectors. Include supported applicability, not only exempt products. Never manufacture missing facts, fill from another request, or read restricted monitoring values.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The plan lead added the existing `src/los/review/atr.py` reader to the
scope for the proof check. A TRID source from another request cannot
create an ATR case. A foreign or unproved HPML source cannot add
pricing to an otherwise supported TRID case.

The gate passed 19 tests at `f0f37854`. Lint and 44 supplementary
mapping tests passed. The tests cover both recorded HPML probes,
unobserved rate dates, resale dates and thresholds, dated local policy,
TRID receipt, and mismatched scope. The legacy March witness uses the
December carry-forward APOR of 7.280 percent. The separate 2027 local
continuity schedule uses 7.30 percent for the same product term.

Full mapping acceptance remains open. The available ATR mapper does
not project payment, QM designation, balloon, or simultaneous-debt
facts. The sealed 1.1 wire does not carry the later county-limit
supplement. The two dated probes cover fixed 30-year products. Continue
with an independently recorded source for any new native fact and
run the exact mortgage mapping gate again.

### Resolution directives · 2026-12-16

Apply Section 7.1 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- Target the installed Foundation 1.1 wire (`contract_version: "1.1"`); do NOT block waiting for the optional wire 1.3 county-limit supplement.
- ATR payment, QM designation, balloon, and simultaneous-debt controls are verified at the LOS operational layer (`verify_rdd_d17_atr.py`, `tests/api/test_t12_atr.py`, `tests/rules/test_ar22.py`) and honestly omitted where unmodeled on wire 1.1.
- Confirm the unchanged header gate (`tests/review/test_mortgage.py`) passes cleanly on the current tree, verify `docs/mapping/mortgage.csv` documents mapped fields and withheld boundaries, and mark `14-map-mortgage` `done`.

## Closure evidence

The unchanged mortgage gate passed 19 tests. The mapping CSV records the ATR operational evidence outside wire 1.1 and the optional county-limit supplement boundary.
