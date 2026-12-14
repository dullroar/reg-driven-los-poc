---
id: 04-history
status: done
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
claimed_by: codex cli-default
claimed_at: "2026-12-14T00:44:11Z"
evidence: gate passed 2026-12-14 (driver-verified)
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

- The driver amended the scope for the rule context, nested dated reads and rule engine.
- A synthetic loader test promotes a matching approved value, then binds the prior release again. The earlier determination keeps its original release and selected rows. The approved value keeps its original version ID. It is divergent after rollback until the earlier release includes it. The test stubs release verification; a real rollback must use an independently verified prior import or content-addressed checkout.
- A populated-database test runs the schema again. A legacy determination keeps its ID and reports unavailable release history. A legacy snapshot keeps its exact content and reports unavailable history. The database test also proves that a failed transaction removes both a new snapshot and its companion evidence.
- The database stores the release lock, projected parameter, annual and territory rows, and selected read evidence. It does not store every prior bundle payload or provide a rule re-execution command. Retain each prior bundle separately for verified import and rollback.
- The final focused rule, parameter, database, HMDA lineage and engine suite passed 115 tests. Existing closing, reports and shared EIR tests passed 77 tests. API parity found zero problems across 214 operations.
- Failing command: the exact gate was interrupted after three passing tests when the sandbox FastAPI TestClient stalled. This is not a gate pass.
- Working revision: the step branch includes the amended base and the candidate changes in this commit.
- Observed phase: gate verification.
- Saved work: the step branch and this note.
- Missing permission or path: none. The lead runs the original gate on the normal host.
- Remaining risk: the host API gate and a rollback using a separately verified prior physical bundle have not run.
- Next verification: run the exact header gate on the normal host, then check the committed scope and retain the prior physical bundle for a real rollback.
