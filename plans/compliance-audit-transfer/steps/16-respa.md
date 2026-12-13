---
id: 16-respa
status: done
depends_on: [15-mla]
touches:
  - src/los/rules/ar20_respa_coverage.py
  - src/los/rules/respa_*.py
  - src/los/deadlines/respa_*.py
  - src/los/deadlines/escrow_*.py
  # Refresh previously stored RESPA review rows before the shared daily overdue check.
  - src/los/deadlines/engine.py
  - src/los/operations/respa*.py
  - src/los/operations/escrow.py
  # Resolve the statutory authority for a voluntary escrow statement in the existing citation operation.
  - src/los/operations/citations.py
  - src/los/workflow/respa_fee_guard.py
  - tests/*/test_*respa*.py
  - tests/*/test_*escrow*.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/respa.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_respa_evidence.py tests/api/test_respa_counseling.py tests/api/test_respa_referral_draft.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/respa.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T01:34:37Z"
evidence: "python3 scripts/dev.py test tests/api/test_respa_evidence.py tests/api/test_respa_counseling.py tests/api/test_respa_referral_draft.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/respa.md passed On 2026-12-12 the unchanged RESPA gate passed independently outside the sandbox with 27 tests and 146 issue files. Another 42 focused API, projection, citation and daily-service tests passed independently. The worker also checked 54 adjacent API and 47 rule and service selections. Rule reads, catalog, API parity, dictionary, lint, context and whitespace passed. All 25 source findings have dispositions. See records/respa.md."
---

# RESPA

Start with [RESPA-F01–F12, F17–F19](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/respa.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-respa/spec.md). Use the [shared disposition method](../goal.md).

Check escrow established at settlement even when voluntary, statement delivery and separate-document evidence, the counseling list before/after its due instant, HELOC/refinancing edges and lender scope. Probe permitted payment, missing price or repeated-receipt evidence, disclosure retention, bona fide error and failed exemption without evidence of a prohibited payment. Use #11’s existing evidence and referral routes.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/respa.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
