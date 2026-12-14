---
id: 07-rights
status: done
depends_on: [06a-baseline]
touches:
  - src/los/deadlines/**
  - src/los/notices/**
  - src/los/rules/ar09_fca_eir_disclosure.py
  - src/los/reports/regimes.py
  - src/los/reports/compliance_file.py
  - src/los/workflow/gates/**
  - src/los/services/review.py
  - tests/deadlines/test_rdd_rights.py
  - tests/reports/test_rdd_outcomes.py
  - tests/workflow/test_rdd_rights.py
lane: none
gate: python3 scripts/dev.py test tests/deadlines/test_rdd_rights.py tests/reports/test_rdd_outcomes.py tests/workflow/test_rdd_rights.py tests/reports/test_regimes.py
requirements: [R2]
claimed_by: codex cli-default
claimed_at: "2026-12-14T01:49:10Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Separate lender reminders from evidenced legal obligations

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Implement the agreed N-05 and DL-25 treatment using TILA status, loan context, lender policy, recipient, form, time and unresolved scope. Keep an additional reminder marked as institution practice when applicable. Retain the hold if evidence is insufficient. Preserve P-16 workflow marks separately from regulatory findings. Map unexpired, due today, past due, policy-only and unknown under S-1 through S-3. Preserve committee and proof limits.

## Acceptance

Exercise yes, no and unknown, mixed requests, one rate, stale recipient, oral or unsupported send, missing switch and approved exception. No suppression of a valid closing control or unsupported claim of breach.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The sealed BRR source proves the checked 2026-12-07 snapshot. It does not
establish legal continuity for 2027. Keep that legal scope in review. The
LOS does not prove written designation by all borrowers, or its absence.
Keep the multiple-borrower formal recipient in review. The written courtesy
to each borrower is a separate check.
