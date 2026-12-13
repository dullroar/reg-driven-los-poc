---
id: 14-llim
status: done
depends_on: [13-hvcre]
touches:
  - src/los/rules/ar15_lending_limit.py
  - src/los/services/guarantees.py
  - src/los/operations/guarantees.py
  # Give the existing offer blocker the recorded AR-15 conflict reason.
  - src/los/workflow/gates/g01_g04.py
  - tests/rules/test_ar15.py
  - tests/api/test_b02_guarantee*.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/llim.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar15.py tests/api/test_b02_guarantees.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/llim.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T01:14:58Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar15.py tests/api/test_b02_guarantees.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/llim.md passed On 2026-12-12 the unchanged lending-limit gate passed independently outside the sandbox with 46 tests and 144 issue files. Another 87 guarantee, relationship and offer-gate tests passed. Lint, context, rule reads and whitespace passed. All 18 findings have dispositions. See records/llim.md."
---

# LLIM

Start with [LLIM-F01–F09, F11–F12, F18](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/llim.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-llim/spec.md). Use the [shared disposition method](../goal.md).

AR-15 already adds borrower and attributed exposures and scoped guarantees. Probe a conflicting recorded file total and missing relationship or scoped-liability evidence, including empty-versus-unrecorded lists and duplicate exclusions. Preserve the distinction between a failed permission and an over-limit total. Record the disposition of legacy commitments, mergers and violation plans outside the existing origination path.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/llim.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
