---
id: 20-ybs
status: done
depends_on: [19-vmi]
touches:
  - src/los/rules/ar14_ybs.py
  # An actual consummation fact replaces the planned classification before booking freezes it.
  - src/los/rules/engine.py
  # Refresh an already consummated loan before its first booking snapshot.
  - src/los/workflow/closing.py
  - src/los/reports/ybs.py
  - tests/rules/test_ar14.py
  - tests/api/test_b04_classification_report.py
  # Verify the sourced YBS receiver in the existing reporting directory API.
  - tests/api/test_reports.py
  - tests/web/test_reports.py
  - tests/reports/test_b04_classification_report.py
  # Exercise the existing consummation and booking sequence through the frozen YBS snapshot.
  - tests/workflow/test_closing.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/ybs.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar14.py tests/reports/test_b04_classification_report.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/ybs.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T02:20:53Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar14.py tests/reports/test_b04_classification_report.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/ybs.md passed On 2026-12-12 the unchanged YBS gate passed independently with 67 tests and 150 issue files. Another 72 closing, booking, results and reporting API tests passed independently outside the sandbox, including legacy recheck and rollback. Catalog, parameters, rule reads, lint, context and whitespace passed. All 16 findings have dispositions. See records/ybs.md."
---

# YBS

Start with [YBS-F01–F08, F13–F16](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/ybs.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-ybs/spec.md). Use the [shared disposition method](../goal.md).

AR-14 already counts primary obligors, uses gross cash farm income, and looks through some closely held entities. Compare date and inclusive age/experience boundaries, the effective income threshold, primary-obligor attribution and the entity income case. Probe joint and entity records and historical periods. Keep the result a classification and distinguish FCA guidance from statutory eligibility.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/ybs.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
