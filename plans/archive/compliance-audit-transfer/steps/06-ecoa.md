---
id: 06-ecoa
status: done
depends_on: [05-cev]
touches:
  - src/los/rules/ar06_reg_b_notice_regime.py
  - src/los/rules/ar_joint_intent.py
  - src/los/deadlines/notice_clocks.py
  - src/los/deadlines/engine.py
  - src/los/deadlines/ended_duties.py
  - src/los/notices/**
  - src/los/reports/regimes.py
  - src/los/services/daily.py
  - tests/deadlines/**
  - tests/notices/**
  - tests/api/test_joint_intent_offer.py
  - tests/services/test_decision.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/ecoa.md
lane: none
gate: python3 scripts/dev.py test tests/deadlines tests/notices tests/api/test_joint_intent_offer.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/ecoa.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:28:56Z"
evidence: "python3 scripts/dev.py test tests/deadlines tests/notices tests/api/test_joint_intent_offer.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/ecoa.md passed on 2026-12-12 outside the sandbox. 469 gate tests, 86 independently rerun related tests, and 136 issue files passed. The regressions cover linked notices, cure closure and connected counteroffer clocks. All 40 decision-service tests passed after the combined notice assertions were corrected. See records/ecoa.md."
---

# ECOA

Start with [ECOA-F01–F10, F14, F17](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/ecoa.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-ecoa/spec.md). Use the [shared disposition method](../goal.md).

Probe active, overdue and withdrawn duties after an incomplete application, both possible start events, a conforming whole notice, declined counteroffers and the creditor notice clock. Compare actual notice text and small-business recipients and reasons. Check joint-intent evidence, spouse signatures and the capacity-versus-scoring distinction with existing Regulation B rules.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/ecoa.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.

Include the deadline engine where it matches an action or notice to the
ECOA clock that it satisfies.

Include the regime report so it can distinguish the applicant cure window
from the lender notice duty. The existing window still controls closure.

Include the daily incomplete-file closure because older stored cure deadlines
can refer to a deficient notice. Validate the notice before closure.

Two service tests expected the combined notice to leave DL-10 open. The
full check found them after the linked-notice fix. Include these tests to
verify the exact notice that meets the deadline and the separate acceptance.
