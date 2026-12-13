---
id: 05-cev
status: done
depends_on: [04-brr]
touches:
  - src/los/rules/ar13_collateral_evaluation_type.py
  - src/los/services/valuation.py
  - src/los/workflow/gates/g01_g04.py
  - src/los/operations/valuation*.py
  - tests/rules/test_ar13.py
  - tests/services/test_valuation.py
  - tests/api/test_valuations.py
  - docs/spec/issues/**
  - data/reference/**
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/cev.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar13.py tests/services/test_valuation.py tests/api/test_valuations.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/cev.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:22:00Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar13.py tests/services/test_valuation.py tests/api/test_valuations.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/cev.md passed on 2026-12-12 outside the sandbox. 85 gate tests, 43 related G-03 tests, and 135 issue files passed. Catalog, dictionary, and rule-read checks passed. See records/cev.md."
---

# CEV

Start with [CEV-F01–F07, F09, F13–F14](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/cev.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-cev/spec.md). Use the [shared disposition method](../goal.md).

AR-13 accepts the recorded abundance-of-caution Boolean for a collateral link. Probe whether independently sufficient support and property-level qualification are established. The valuation service already checks independence and asks for an attestation. Test an appraiser who actually participated in the credit decision, competency, and valuation date and value basis where LOS uses them.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/cev.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.

The collateral-link assessment adds a catalog fact. Include the generated
data dictionary that documents the fact.

For AR-13, include the G-03 check that reads the valuation the decision
relies on. An explicit non-appraisal kind cannot meet an appraisal duty.
