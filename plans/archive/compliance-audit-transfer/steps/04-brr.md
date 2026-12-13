---
id: 04-brr
status: done
depends_on: [03-atr]
touches:
  - src/los/rules/fca_rights_scope.py
  - src/los/deadlines/fca_*
  - src/los/deadlines/notice_clocks.py
  - src/los/deadlines/conditions.py
  - src/los/deadlines/engine.py
  - src/los/services/review.py
  - src/los/notices/**
  - tests/*/test_*fca*
  - tests/services/test_review.py
  - tests/deadlines/test_conditions.py
  - tests/notices/**
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/brr.md
lane: none
gate: python3 scripts/dev.py test tests/services/test_review.py tests/reports/test_fca_rights_scope.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/brr.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:16:27Z"
evidence: "python3 scripts/dev.py test tests/services/test_review.py tests/reports/test_fca_rights_scope.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/brr.md passed on 2026-12-12 outside the sandbox. 27 gate tests, 193 related tests, and 134 issue files passed. The regressions cover committee decision order and written rate-review evidence. See records/brr.md."
---

# BRR

Start with [BRR-F01–F10](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/brr.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-brr/spec.md). Use the [shared disposition method](../goal.md).

Compare the existing FCA notice receipts and committee review flow against paragraph (b) and (c) waiver evidence, the decision trigger, conflicting evidence, written rate-review notice and authorized recipient, stock risk, and the right to appear and receive evaluations. Keep the existing actual-receipt/reversal guards. Record loan-sale or servicing duties outside origination.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/brr.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.

The dated differential-rate setting can be missing. Include the DL-25
condition and its focused tests to verify that the closing control retains
that unresolved evidence.

The deadline engine supplies completion events to the closing condition.
Include its event filter so a recorded oral notice cannot count as written
delivery. Earlier events with no delivery method need separate review.
