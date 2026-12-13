---
id: 19-vmi
status: done
depends_on: [18-trid]
touches:
  - src/los/rules/ar07_reg_b_appraisal_and_monitoring.py
  - src/los/monitoring.py
  - src/los/operations/monitoring.py
  - src/los/reports/hmda_fig_monitoring.py
  # Freeze the restricted per-party collection context and its fact ID with the register row.
  - src/los/reports/hmda.py
  - tests/test_monitoring.py
  - tests/api/test_monitoring.py
  - tests/reports/test_hmda_fig_monitoring.py
  - tests/reports/test_hmda_lar.py
  # Preserve the existing export assertions with explicit eligible and legacy restricted evidence.
  - tests/reports/test_reports.py
  - docs/spec/issues/**
  - data/reference/**
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/vmi.md
lane: none
gate: python3 scripts/dev.py test tests/test_monitoring.py tests/api/test_monitoring.py tests/reports/test_hmda_fig_monitoring.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/vmi.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T02:09:32Z"
evidence: "python3 scripts/dev.py test tests/test_monitoring.py tests/api/test_monitoring.py tests/reports/test_hmda_fig_monitoring.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/vmi.md passed On 2026-12-12 the unchanged monitoring gate passed independently outside the sandbox with 40 tests and 149 issue files. Another 87 protected HMDA report, lineage, control and acceptance tests passed independently. The worker checked 100 adjacent selections. Catalog, dictionary, rule reads, API parity, lint, context and whitespace passed. All 19 findings have dispositions. See records/vmi.md."
---

# VMI

Start with [VMI-F01–F05, F08, F11–F12, F15–F18](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/vmi.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-vmi/spec.md). Use the [shared disposition method](../goal.md).

Compare the monitoring interface and HMDA projection to written application, remote and video collection, applicant versus co-applicant, justified exceptions and unknown community-property conditions. Reuse the ECOA inquiry semantics where they concern the same duty. Test no collection, prohibited request, collection gap and policy exception separately.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/vmi.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
