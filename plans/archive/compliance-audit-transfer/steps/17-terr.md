---
id: 17-terr
status: done
depends_on: [16-respa]
touches:
  - src/los/rules/ar12_territory.py
  - src/los/reports/regimes.py
  - src/los/workflow/gates/g01_g04.py
  - src/los/workflow/gates/g05_g07.py
  - tests/rules/test_ar12.py
  - tests/reports/test_regimes.py
  - tests/workflow/**
  - docs/spec/issues/**
  - data/reference/**
  # Regenerate the dictionary for the application territory evidence used at closing.
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/terr.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar12.py tests/reports/test_regimes.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/terr.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T01:48:44Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar12.py tests/reports/test_regimes.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/terr.md passed On 2026-12-12 the unchanged territory gate passed independently with 47 tests and 147 issue files. Independent adjacent gate and notice checks passed 141 tests before extraction. The worker reran 69 G-05 workflow tests after extraction. Catalog, dictionary, rule reads, lint, context and whitespace passed. All 13 findings have dispositions. See records/terr.md."
---

# TERR

Start with [TERR-F01–F07, F09–F12](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/terr.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-terr/spec.md). Use the [shared disposition method](../goal.md).

AR-12 currently reports application-wide notice or concurrence on file via dated facts. Probe reviews before the loan is made, each affected institution, planned versus actual dates and the reason a duty does not apply. Keep a file completion stop distinct from a recorded violation. Record purchased loans and leases against the LOS transaction boundary.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/terr.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
