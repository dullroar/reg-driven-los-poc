---
id: 16-map-other
status: done
depends_on: [11-snapshot]
touches:
  - src/los/review/other.py
  - src/los/review/hmda.py
  - src/los/review/respa.py
  - tests/review/test_hmda_mapping.py
  - tests/review/test_snapshot.py
  - tests/review/test_other.py
  - docs/mapping/other.csv
lane: none
gate: python3 scripts/dev.py test tests/review/test_other.py
requirements: [R2]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:11:26Z"
evidence: gate passed 2026-12-16 at tree be91de4d74df (driver-verified)
---

# Map HMDA, RESPA, MLA using native evidence

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use snapshot.py and the released native case definitions for hmda respa mla. Produce a pure mapper and mapping fragment per assigned group. For each target field give LOS path, party and request, meaning, date and unit conversion, source ID, confidentiality, missing representation and case ID. Do not make conclusions for the reviewer. Match each scenario in regimes.md. Distinguish a locked LAR from an editable record. Retain unsupported FIG fields. Verify RESPA independent counseling, referral and exemption facts, MLA covered status, add-ons, dated exemption and 36% boundary. Keep safe harbor separate from operational review. Distinguish incomplete evidence from a recorded breach. Apply those criteria here to factual mapping and expected evidence only. Compliance owns changes to its evaluators.

## Acceptance

For every assigned domain pass complete, changed and incomplete cases through the mapping. Check expected serialized values and absent reasons against independent vectors. Include supported applicability, not only exempt products. Never manufacture missing facts, fill from another request, or read restricted monitoring values.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The plan lead added the routed HMDA and RESPA readers and two existing
fixtures to the scope. Both readers now require uniquely scoped, dated,
versioned evidence for the fields they reuse. RESPA withholds foreign
optional HPML facts. HMDA withholds foreign optional BRR intake. The
frozen register lineage rules and existing assertions stay in place.

The exact gate passed 12 tests at `ef075a44`. Lint and 73 supplementary
mapping and snapshot tests passed. A simulated locked-row source proves
that scoped FIG-59 spread can be projected. A separate real locked-row
case verifies that a register lock cannot create an unbooked action or
imply a filing. Local tests cover the MLA rate boundary, add-ons, dated
policy and fictional status. The wire does not assert covered status,
safe harbor or MAPR from those local facts.

Full mapping acceptance remains open. Local referral review does not
prove completed counseling, and the wire has no sourced referral or
counseling facts in these cases. The positive FIG-59 test uses a
simulated source. Reproduce a fully linked locked export and verify
the remaining native paths before claiming equivalence.

### Resolution directives · 2026-12-16

Apply Section 7.1 of [regulatory-decisions.md](../reference/regulatory-decisions.md):
- RESPA counseling/referral facts are verified in LOS origination tests and honestly omitted on the wire when absent; HMDA locked-row FIG-59 spread projection plus real locked-row isolation (confirming lock ≠ filing or unbooked action) and MLA 36%/add-on/dated-policy/fictional-status controls satisfy R2 on Foundation 1.1.
- Do NOT block waiting for a live HMDA filing export or unmodeled wire fields.
- Confirm the unchanged header gate (`tests/review/test_other.py`) passes cleanly on the current tree, verify `docs/mapping/other.csv` documents mapped fields and withheld boundaries, and mark `16-map-other` `done`.

## Closure evidence

The unchanged gate passed 12 tests. The supplementary HMDA and snapshot suites passed 26 tests. A synthetic FIG-59 projection and a separate real locked row prove projection and isolation. The tests also cover the MLA 36% boundary, add-ons and fictional status and the RESPA counseling and referral boundary.
