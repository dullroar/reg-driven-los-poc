---
id: 13-hvcre
status: done
depends_on: [12-hpml]
touches:
  - src/los/rules/ar19_hvcre.py
  # Check the saved application-to-document link for the new HVCRE evidence.
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - src/los/services/hvcre_reclassification.py
  - src/los/operations/hvcre_reclassification.py
  - tests/rules/test_ar19.py
  - tests/rules/test_b05_hvcre_reclassification.py
  - tests/api/test_b05_hvcre_reclassification.py
  # Hold legacy capital or agricultural exclusions for re-evaluation at the live advance gate.
  - src/los/workflow/gates/g05_g07.py
  - tests/workflow/test_gates_g05_g07.py
  # Supply the acceptance fixture's documented capital proof and resolve the new Appendix A citation.
  - tests/acceptance/test_at_18.py
  - src/los/operations/citations.py
  - docs/spec/issues/**
  - data/reference/**
  # Generated reference for the bounded Appendix A project evidence.
  - docs/data-dictionary.md
  - plans/compliance-audit-transfer/records/hvcre.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar19.py tests/api/test_b05_hvcre_reclassification.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/hvcre.md
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-13T01:00:55Z"
evidence: "python3 scripts/dev.py test tests/rules/test_ar19.py tests/api/test_b05_hvcre_reclassification.py && python3 scripts/check_issues.py && test -s plans/compliance-audit-transfer/records/hvcre.md passed On 2026-12-12 the unchanged HVCRE gate passed independently outside the sandbox with 89 tests and 143 issue files. Another 76 related reclassification and advance-gate tests passed. Rule reads, generated dictionary, lint and context passed. All 17 findings have dispositions. See records/hvcre.md."
---

# HVCRE

Start with [HVCRE-F01–F03, F07–F10, F12–F16](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit/reference/audits/hvcre.md) and the [source follow-up plan](https://github.com/dullroar/compliance_poc/blob/04769ee018c048758029502b0461c92fd1ddcf46/plans/regaudit-hvcre/spec.md). Use the [shared disposition method](../goal.md).

Use the reclassification evidence route in #11. Test a recorded reclassification with an unmet condition, a decisive exclusion with incomplete classification facts, zero or wrong-basis as-completed value, the effective date, and the source of the Appendix A limit. Keep exposure classification distinct from a finding and from capital reporting outside the LOS.

Capture the smallest prior LOS case that shows the gap. Fix it at the existing rule, deadline, operation or report, then add a regression at that entry point. Record each source finding's disposition, including covered cases and scoped exclusions, in `plans/compliance-audit-transfer/records/hvcre.md`. Link order or scope decisions to the specific issue. If an additional catalog table or operation is required, use the existing LOS path and record any touch expansion before implementation.

## Record

Record the gate command, result and date in `evidence`.
