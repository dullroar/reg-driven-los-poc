---
id: 09-fcra
status: done
depends_on: [08-esign]
touches:
  - src/los/rules/ar17_fcra_adverse_action.py
  - src/los/rules/ar18_risk_based_pricing.py
  - src/los/deadlines/score_*.py
  - src/los/operations/score_notice_basis.py
  - src/los/services/disclosures.py
  - src/los/services/score_notice_basis.py
  - src/los/notices/**
  - tests/rules/test_ar17.py
  - tests/rules/test_ar18.py
  - tests/api/test_score_notices.py
  - tests/api/test_score_notice_basis.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/fcra.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar17.py tests/rules/test_ar18.py tests/api/test_score_notices.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/fcra.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T00:01:03Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar17.py tests/rules/test_ar18.py tests/api/test_score_notices.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/fcra.md passed On 2026-12-12, the unchanged FCRA gate passed independently outside the sandbox: 56 tests and 139 issue files. Another 68 related tests, lint, context, and rule-read checks passed. All 17 source findings have dispositions. See records/fcra.md."
---

# FCRA

Start with [FCRA-F01–F07, F10, F13, F16–F17](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/fcra.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-fcra/spec.md). Use the [shared disposition method](../goal.md).

Probe order on the day of the first open-end transaction, distinct choice of the score disclosure and pricing notice, tier/cutoff and prescreen qualifiers, and adverse-action content. Check conditions for third-party and affiliate data only where LOS accepts it. Preserve AR-17/18 and the score notice evidence work in #11.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/fcra.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.

Include the score notice sender to check a recorded first open-end use.
Include its basis service to verify the chosen disclosure route and its terms.
