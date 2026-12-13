---
id: 11-hmda
status: done
depends_on: [10-fzd]
touches:
  - src/los/rules/ar08_hmda.py
  - src/los/reports/hmda*.py
  - src/los/operations/hmda.py
  # HMDA-F15 needs final action evidence before the G-08 register lock.
  - src/los/workflow/gates/g08.py
  - tests/reports/test_hmda*.py
  - tests/api/test_hmda*.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/hmda.md
lane: none
gate: python3 scripts/dev.py test tests/reports/test_hmda_fig_validation.py tests/reports/test_hmda_lar.py tests/api/test_hmda_lock_decisions.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/hmda.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T00:26:33Z"
evidence: "python3 scripts/dev.py test tests/reports/test_hmda_fig_validation.py tests/reports/test_hmda_lar.py tests/api/test_hmda_lock_decisions.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/hmda.md passed On 2026-12-12 the unchanged HMDA gate passed independently outside the sandbox, with 70 tests and 141 issue files. Another 123 adjacent HMDA, filing, monitoring and lineage tests passed. Lint, context and rule reads passed. All 20 source findings have dispositions. See records/hmda.md."
---

# HMDA

Start with [HMDA-F01–F09, F15–F19](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/hmda.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-hmda/spec.md). Use the [shared disposition method](../goal.md).

AR-08 already represents fiduciary capacity and agricultural purpose. Probe the dwelling/use distinction and missing reverse-mortgage evidence. Check Appendix B collection edges, negative properly scaled income, conditional not-applicable codes, ULI checks, county consistency and borrower/loan data at the locked FIG row. Retain #11’s distinct lineage, filing and transmittal assertions.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/hmda.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
