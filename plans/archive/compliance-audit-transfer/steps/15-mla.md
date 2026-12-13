---
id: 15-mla
status: done
depends_on: [14-llim]
touches:
  - src/los/rules/ar21_mla_coverage.py
  - src/los/rules/mla_*.py
  # Read exact scoped MAPR evidence before relying on a saved asset-purchase exclusion.
  - src/los/rules/sources.py
  - src/los/services/mla*.py
  - src/los/deadlines/mla*.py
  - src/los/operations/mla*.py
  - src/los/workflow/gates/mla*.py
  - tests/*/test_*mla*.py
  - tests/test_mla*.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/mla.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_mla_coverage_draft.py tests/api/test_c06_mla_explicit_scope_review.py tests/test_mla_disclosure_pure_private.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/mla.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T01:24:22Z"
evidence: "python3 scripts/dev.py test tests/api/test_mla_coverage_draft.py tests/api/test_c06_mla_explicit_scope_review.py tests/test_mla_disclosure_pure_private.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/mla.md passed On 2026-12-12 the unchanged MLA gate passed independently outside the sandbox with 17 tests and 145 issue files. The financed-cost API regression also passed independently. Worker ran 64 step and adjacent tests, then 32 follow-up tests, and both MLA HTTP cases. Lint, context, rule reads and whitespace passed. All 21 findings have dispositions. See records/mla.md."
---

# MLA

Start with [MLA-F01–F07, F11–F12, F14, F16–F17, F19–F20](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/mla.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-mla/spec.md). Use the [shared disposition method](../goal.md).

PR #11 already models processing-time checks, disclosure and toll-free alternatives. Probe inconclusive checks, ordering up to obligation, claimed exemption with incidental credit, closed/open MAPR and empty charge evidence, and the specific prohibited account access or allotment conditions. Keep status, safe-harbor evidence and enforcement distinct.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/mla.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
