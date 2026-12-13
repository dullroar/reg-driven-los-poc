---
id: 10-fzd
status: done
depends_on: [09-fcra]
touches:
  - src/los/rules/ar16_flood.py
  - src/los/rules/flood_escrow*.py
  - src/los/deadlines/flood_*.py
  - src/los/services/flood_completion.py
  - src/los/operations/flood_completion.py
  # FZD-F04 uses the existing while-owned class for retained assurance.
  - src/los/retention.py
  # FZD-F03 loan-level closing and disbursement coverage.
  - src/los/workflow/gates/g05_g07.py
  - tests/rules/test_ar16*.py
  # FZD-F04 assurance retention regression.
  - tests/test_retention.py
  - tests/api/test_a14_flood*.py
  # Static role contract for the FZD-F04 assurance operation.
  - tests/api/operation_roles.d/a14-duty-recurrence.csv
  # FZD-F03 regression through the existing gate.
  - tests/workflow/test_s09_flood_coverage.py
  - docs/spec/issues/**
  - data/reference/**
  # Generated for the FZD-F04 assurance operation.
  - docs/api.md
  # Generated for the FZD-F04 assurance operation.
  - docs/openapi.json
  # Generated for the pledged contents and policy scope facts.
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/fzd.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar16.py tests/rules/test_ar16_escrow.py tests/api/test_a14_flood_completion.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/fzd.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T00:09:14Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar16.py tests/rules/test_ar16_escrow.py tests/api/test_a14_flood_completion.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/fzd.md passed On 2026-12-12 the unchanged flood gate passed independently outside the sandbox, with 116 tests and 140 issue files. Another 111 related tests and 16 screen tests passed. API parity, catalog, data dictionary, rule reads, lint and context passed. All 20 findings have dispositions. See records/fzd.md."
---

# FZD

Start with [FZD-F01–F09, F12, F17](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/fzd.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-fzd/spec.md). Use the [shared disposition method](../goal.md).

Run the sibling counterexamples through AR-16 and the flood completion work in #11. Check small-loan and self-insured-property exemptions, form gaps alongside independently recorded insurance defects, combined building and contents amount, seller assurance, and unknown escrow exceptions. Identify borrower, servicer and FEMA duties at origination. Record later force-placement scope unless an origination hook already consumes it.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/fzd.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
