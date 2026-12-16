---
id: 18a-directory
status: done
depends_on: [18-operation]
touches:
  - src/los/operations/regimes.py
  - src/los/reports/regimes.py
  - src/los/reports/compliance_file.py
  - src/los/suite_data.py
  - tests/api/test_rdd_domains.py
  - tests/reports/test_rdd_domains.py
  - src/los/api/openapi.py
  - src/los/api/app.py
  - docs/api.md
  - docs/openapi.json
  - tests/api/test_operation_roles.py
  - tests/api/operation_roles.d/rdd-acts.csv
lane: none
gate: python3 scripts/dev.py test tests/api/test_rdd_domains.py tests/reports/test_rdd_domains.py tests/api/test_regimes.py tests/reports/test_regimes.py tests/api/test_operation_roles.py && python3 scripts/check_api_parity.py --docs
requirements: [R5]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:40:24Z"
evidence: gate passed 2026-12-16 at tree 213e8803fdae (driver-verified)
---

# Expose the 18 independent domain results and legacy aliases

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Add a backward-compatible suite directory projection to the authorized read API and compliance file. Follow alignment.md for the two splits, E-SIGN evidence and six aliases. Read local determinations only. This read must never invoke Compliance. Report stage, support, outstanding evidence and reason independently for each domain. Show when a review is required. Keep role and file checks, the 15 legacy keys, old routes, history and different 17-row report index. Regenerate API docs.

## Acceptance

Compare exact keys, order, expansions and primary links to the release. Prove separate outcomes for ATR and TRID, ECOA and VMI, plus withdrawn electronic consent. One act counted once. No inherited green indicator, invented duty, extra auditor domain, unauthorized data, subprocess or write.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The API and compliance file expose the 18 released domains in order alongside
their local evidence states. The existing role checks and legacy report remain
in use. The named test set passed 71 cases and the API parity check passed.
The exact dependency chain remains open.

### Resolution directives · 2026-12-16

After `18-operation` is `done`, re-verify the unchanged header gate (18 released domains in order, separate ATR/TRID and ECOA/VMI outcomes, E-SIGN withdrawal, local-only read without calling Compliance, and API parity), then mark `18a-directory` `done`.

## Closure evidence

The unchanged directory gate passed 71 tests and API parity reported zero problems. The local read preserves all 18 released domains in order, separate ATR and TRID and ECOA and VMI states, the E-SIGN withdrawal and the historical aliases. A supplemental probe at candidate 8f936e64 made reviewer transport fail if the local directory attempted to call it and the directory read passed.
