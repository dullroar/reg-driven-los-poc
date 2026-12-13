---
id: 18-trid
status: done
depends_on: [17-terr]
touches:
  - src/los/rules/ar04_trid_coverage.py
  - src/los/deadlines/trid.py
  - src/los/services/tolerance.py
  # Apply a verified lower rate-lock points baseline in its existing calculator.
  - src/los/calc/tolerance_revision.py
  - src/los/services/trid_completion.py
  - src/los/operations/trid_completion.py
  - tests/deadlines/test_trid.py
  - tests/calc/test_t04_tolerance.py
  - tests/workflow/test_t04*.py
  - tests/api/test_*trid*.py
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/trid.md
lane: none
gate: python3 scripts/dev.py test tests/deadlines/test_trid.py tests/workflow/test_t04_tolerance_snapshot.py tests/api/test_a12_trid_completion.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/trid.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T02:01:04Z"
evidence: "python3 scripts/dev.py test tests/deadlines/test_trid.py tests/workflow/test_t04_tolerance_snapshot.py tests/api/test_a12_trid_completion.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/trid.md passed On 2026-12-12 the unchanged TRID gate passed independently outside the sandbox with 45 tests and 148 issue files. Another 28 calculation and receipt tests passed independently. The worker checked 156 adjacent selections and passed both HTTP tolerance and correction cases with 252 checks. Rule reads, lint, context and whitespace passed. All 17 findings have dispositions. See records/trid.md."
---

# TRID

Start with [TRID-F01–F10, F14, F16](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/trid.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-trid/spec.md). Use the [shared disposition method](../goal.md).

PR #11 already builds tolerance snapshots, lender credit lines and corrected disclosures. Probe evidenced earlier receipt, both business-day definitions and holidays, unperformed services, general/specific lender credits, revised lower baselines and failed cures. Check multiple corrected CDs and natural-person, creditor and exemption evidence on the LOS scope route.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/trid.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
