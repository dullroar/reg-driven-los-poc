---
id: 02-common
status: done
depends_on: [01-inventory]
touches:
  - src/los/reports/regimes.py
  - src/los/reports/compliance_file.py
  - src/los/web/routes/dashboard.py
  - src/los/deadlines/engine.py
  - src/los/deadlines/conditions.py
  - src/los/rules/base.py
  - tests/reports/test_regimes.py
  - tests/reports/test_compliance_file.py
  - tests/deadlines/**
  - docs/spec/issues/**
  - data/reference/**
  - plans/compliance-audit-transfer/records/common.md
lane: none
gate: python3 scripts/dev.py test tests/reports/test_regimes.py tests/reports/test_compliance_file.py tests/deadlines && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/common.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:00Z"
evidence: "python3 scripts/dev.py test tests/reports/test_regimes.py tests/reports/test_compliance_file.py tests/deadlines && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/common.md passed on 2026-12-12 outside the sandbox. 331 tests passed and 130 issue files passed. Two regressions exposed missing evidence at baseline. The dashboard and compliance file screen checks passed 11 tests after the presentation repair. See records/common.md."
---

# Common

Use the shared rows of the [transfer register](../reference/findings.md). Test unknown coverage with a recorded adverse fact, a missing action before and after its due time, a policy exception, and an expired or missing authority. Preserve the fact, subject, clock, source and explanation. Make unknown or pending evidence visible in the LOS report while preserving a stop where a workflow requires proof to continue. Use the existing rules and report paths to show the result. Give staff the fact or action needed, and give the examiner the fact, outcome and authority. Record the differences between LOS statuses and the sibling conventions. Any owner decision or open reading stays visible in a specification issue.

## Record

Record the gate command, result and date in `evidence`.

The checkpoint full suite found that the dashboard renders machine fact
references in the new reasons. The scope includes the dashboard route to
format these references for readers. The existing gate is unchanged.
