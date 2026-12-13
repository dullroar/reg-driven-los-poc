---
id: 08-esign
status: done
depends_on: [07-elig]
touches:
  - src/los/notices/send.py
  - src/los/operations/notices.py
  - src/los/db/schema/46_communications.sql
  - src/los/deadlines/trid.py
  - tests/notices/test_send.py
  - tests/api/test_notices_fees.py
  # Static role contract for the added notice operation.
  - tests/api/test_operation_roles.py
  - tests/deadlines/test_trid.py
  - docs/spec/issues/**
  - data/reference/**
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/esign.md
lane: none
gate: python3 scripts/dev.py test tests/notices/test_send.py tests/api/test_notices_fees.py tests/deadlines/test_trid.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/esign.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:51:34Z"
evidence: "python3 scripts/dev.py test tests/notices/test_send.py tests/api/test_notices_fees.py tests/deadlines/test_trid.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/esign.md passed on 2026-12-12 outside the sandbox. 78 gate tests, 15 schema tests, and 138 issue files passed. API parity and generated documents passed. See records/esign.md."
---

# ESIGN

Start with [ESIGN-F01–F07, F10–F11, F15–F17](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/esign.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-esign/spec.md). Use the [shared disposition method](../goal.md).

N-R3 currently records party, time and method and gates on natural-person status plus prior consent. Probe consumer purpose, exemption and delivery basis, consent order and access evidence, hardware or software change and renewed consent, retainability, and two consumers at separate delivery times. Preserve the ability to stop an unsupported electronic delivery and use a supported delivery route. Record scope for FCA part 609 and exempt records.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/esign.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.

Include the generated API and data dictionary files for the operation
and tables that record electronic delivery evidence.
