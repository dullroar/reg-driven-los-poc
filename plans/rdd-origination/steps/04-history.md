---
id: 04-history
status: pending
depends_on: [03-project]
touches:
  - src/los/params.py
  - src/los/suite_data.py
  - src/los/db/**
  - src/los/operations/parameters.py
  - src/los/rules/base.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar22_ability_to_repay.py
  - src/los/rules/determinations.py
  - src/los/rules/engine.py
  - src/los/reports/lineage.py
  - data/reference/system_tables.d/rdd.csv
  - docs/data-dictionary.md
  - tests/test_rdd_history.py
  - tests/db/test_rdd_history.py
  - tests/api/test_rdd_parameters.py
lane: none
gate: python3 scripts/dev.py test tests/test_rdd_history.py tests/db/test_rdd_history.py tests/api/test_rdd_parameters.py tests/test_params.py && python3 scripts/gen_data_dictionary.py --check
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Preserve dual approval, provenance and replay

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Record the release and selected effective rows with each new determination and snapshot. Support populated databases. Preserve legacy IDs and distinguish unavailable historical proof. Detect a different local IC-7 version without disabling proposals or independent approval. Flag divergence until the shared release incorporates it. Never silently replace an approved value on reload. Bind bundle identity to the database so a different checkout cannot imply current policy. Update the dictionary with python3 scripts/gen_data_dictionary.py.

## Acceptance

Test same-person refusal, independent approval, future effective date, mismatch, matched promotion, old lock replay, safe restart and rollback. Existing locked HMDA and booked YBS outputs must stay unchanged.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
