---
id: 07-elig
status: done
depends_on: [06-ecoa]
touches:
  - src/los/rules/ar10_eligibility_class.py
  - src/los/rules/ar11_scope_of_financing.py
  - src/los/workflow/gates/g01_g04.py
  - src/los/workflow/gates/g05_g07.py
  - tests/rules/test_ar10.py
  - tests/rules/test_ar11.py
  - tests/api/test_elig_transfer.py
  - tests/workflow/test_gates_g01_g04.py
  - tests/workflow/test_gates_g05_g07.py
  - docs/spec/issues/**
  - data/reference/**
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/elig.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar10.py tests/rules/test_ar11.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/elig.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T23:41:25Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar10.py tests/rules/test_ar11.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/elig.md passed on 2026-12-12. 82 rule tests and 137 issue files passed. The related API and workflow tests passed 112 outside the sandbox. See records/elig.md."
---

# ELIG

Start with [ELIG-F01–F08, F11, F13, F21](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/elig.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-elig/spec.md). Use the [shared disposition method](../goal.md).

Compare the recorded basis and actual qualification for processing/marketing, the integration-only path, and each legal entity’s documentation duty when the loan is made. Test preferred part-time other-credit purpose and rural-home facts that are unknown. Treat a title III route outside the direct-lender POC as a scope boundary with evidence.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/elig.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.

AR-11 identifies recorded allocations outside the permitted financing scope.
Include the decision gate and its regression so the offer reads that result.

The processing-purpose check adds a catalog fact. Include the generated
data dictionary entry for that evidence.

An allocation can change after the offer. Include the closing gate and its
regression so a newly identified financing limit also holds consummation.

The facts API can edit a processing allocation without a rule rerun. Include
an API regression that records the evidence and checks the live gate.
