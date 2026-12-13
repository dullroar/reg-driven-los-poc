---
id: 03-atr
status: done
depends_on: [02-common]
touches:
  - src/los/rules/ar22_ability_to_repay.py
  - src/los/services/atr.py
  - src/los/services/dti*
  - src/los/operations/atr.py
  - src/los/workflow/gates/atr.py
  - tests/services/test_*atr*
  - tests/*/test_*dti*
  - tests/api/test_t12_atr.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/atr.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_t12_atr.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/atr.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:06:42Z"
evidence: "python3 scripts/dev.py test tests/api/test_t12_atr.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/atr.md passed on 2026-12-12 outside the sandbox. Eight API tests, 75 related tests, and 133 issue files passed. Saved and legacy evidence regressions cover securing dwelling value and a conflicting monthly balloon maximum. See records/atr.md."
---

# ATR

Start with [ATR-F01–F08, F10–F12, F15–F17](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/atr.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-atr/spec.md). Use the [shared disposition method](../goal.md).

AR-22 already records a signed, evidence-linked assessment. Probe omitted bureau debt and totals below their components, third-party review, reliance and rounding, construction-to-permanent scope, effective-dated thresholds and small-creditor/QM prerequisites. Keep demonstrated DTI and monthly-payment coverage.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/atr.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
