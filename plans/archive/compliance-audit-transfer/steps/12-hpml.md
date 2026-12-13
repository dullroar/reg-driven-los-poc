---
id: 12-hpml
status: done
depends_on: [11-hmda]
touches:
  - src/los/rules/ar05_hpml.py
  - src/los/deadlines/valuation_evidence.py
  - src/los/workflow/gates/valuation_copy.py
  # Recheck the documentary basis before relying on a stored HPML resale clearance at G-05.
  - src/los/workflow/gates/g05_g07.py
  - src/los/services/pricing.py
  # Record and recheck the shared E-SIGN evidence for electronic appraisal copies.
  - src/los/services/disclosures.py
  - src/los/deadlines/engine.py
  # Apply the creditor-open-day calendar to the DL-15 appraisal statement clock.
  - src/los/deadlines/notice_clocks.py
  # Select retained delivery evidence by appraisal version before applying E-SIGN ordering.
  - src/los/notices/send.py
  # Record written prior-sale diligence in the existing valuation workflow and reserve the attestation for it.
  - src/los/operations/valuations.py
  - src/los/services/valuation.py
  - src/los/services/facts.py
  - tests/rules/test_ar05*.py
  - tests/api/test_hpml_pending_appraisal.py
  - tests/api/operation_roles.d/s05-valuation.csv
  - tests/workflow/test_hpml_closing_evidence.py
  # Supply real E-SIGN evidence to the existing Reg B waiver scenario.
  - tests/workflow/test_gates_g05_g07.py
  # Keep both existing synthetic APR/HPML cases and supply the required written prior-sale evidence.
  - test-cases/cases.py
  # Record genuine synthetic source review for the existing HPML demonstration mark.
  - data/demo/portfolio/16-hpml.json
  - docs/spec/issues/**
  - data/reference/**
  # Generated API and reference documents for the typed prior-sale review.
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/hpml.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_hpml_pending_appraisal.py tests/workflow/test_hpml_closing_evidence.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/hpml.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T00:39:05Z"
evidence: "python3 scripts/dev.py test tests/api/test_hpml_pending_appraisal.py tests/workflow/test_hpml_closing_evidence.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/hpml.md passed On 2026-12-12 the unchanged HPML gate passed independently outside the sandbox with 18 tests and 142 issue files. Another 206 related tests passed. Catalog, rule reads, parameters, API parity, generated documents, lint and context passed. All 15 findings have dispositions. See records/hpml.md."
---

# HPML

Start with [HPML-F01–F05, F08, F11, F13–F14](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/hpml.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-hpml/spec.md). Use the [shared disposition method](../goal.md).

PR #11 has HPML pending and closing evidence tests. Reproduce the actual delivery versus mail event, copy paths, documented diligence on prior sale and creditor open-day boundaries. Probe a claimed exemption with missing evidence, a conflicting appraisal fact and a conforming limit below the dated baseline. Keep escrow and appraisal applicability separate.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/hpml.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
