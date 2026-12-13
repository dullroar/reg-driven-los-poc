---
id: 21-auditor
status: done
depends_on: [20-ybs]
touches:
  - src/los/reports/compliance_file.py
  - src/los/reports/regimes.py
  - src/los/reports/lineage.py
  - src/los/operations/compliance_file.py
  # Show the same scoped audit evidence in the examiner's existing browser and print view.
  - src/los/web/templates/compliance_file/show.html
  - tests/reports/test_compliance_file.py
  - tests/reports/test_regimes.py
  - tests/api/test_compliance_file.py
  - tests/web/test_compliance_file.py
  - docs/api.md
  - docs/openapi.json
  - docs/spec/issues/**
  - plans/compliance-audit-transfer/records/auditor.md
lane: none
gate: python3 scripts/dev.py test tests/reports/test_compliance_file.py tests/reports/test_regimes.py tests/api/test_compliance_file.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/auditor.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T02:32:13Z"
evidence: "python3 scripts/dev.py test tests/reports/test_compliance_file.py tests/reports/test_regimes.py tests/api/test_compliance_file.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/auditor.md passed On 2026-12-12 the unchanged auditor gate passed independently with 36 tests and 151 issue files. All 21 source IDs and 14 named decisions are recorded. The examiner API and print view expose exact-source spread and request-scoped consummation comparisons, missing records, checks not run and citation review. Adjacent examiner, citation and locked-lineage tests passed (62 in the worker run), and API parity, generated docs, context and whitespace passed. Local API tests ran offline outside the sandbox. See records/auditor.md."
---

# AUDITOR

Start with [AUD-F01–F08, F10–F11, F14, F16–F19, F21](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/auditor.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-auditor/spec.md). Use the [shared disposition method](../goal.md).

Use the LOS compliance file and lineage. Check for missing projections, duplicate or unknown authority IDs, and conflicting amount, date, coverage, APR or purpose for the same subject and event. Compare party, scope and event meanings before comparing values. Carry source fact IDs and recorded-at dates. An expected check that did not run remains visible. Add no second evaluator.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/auditor.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
