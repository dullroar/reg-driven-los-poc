---
id: 07a-hpml-close
status: done
depends_on: [07-rights]
touches:
  - src/los/workflow/gates/g05_g07.py
  - src/los/rules/ar05_hpml.py
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - tests/workflow/test_closing.py
  - tests/workflow/test_gates_g05_g07.py
  - tests/workflow/test_hpml_closing_evidence.py
gate: python3 scripts/dev.py test tests/workflow/test_closing.py tests/workflow/test_hpml_closing_evidence.py tests/reports/test_compliance_file.py tests/api/test_hpml_pending_appraisal.py tests/rules/test_ar05.py && python3 scripts/check_rule_reads.py
lane: none
requirements: [R2]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:02:58Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Verify that the HPML principal still matches at closing

The 06-pricing principal check blocks 21 established closing tests with
`G05_HPML_PRINCIPAL_REVIEW`. It reads the present candidate amount, which
can also match changed executed terms while an old determination remains
current. Verify the amount and version used by the actual determination
where the principal controls its outcome. Compare them with the
same-request executed terms known to the closing act. A change or missing
evidence must still hold until the correct determination is supported.

Read the existing closing and HPML evidence paths and preserve their
controls. If an existing synthetic fixture lacks the principal fact that
the current gate reads, supply correctly sourced determination and amount
evidence through its fixture setup. Keep every protected assertion. Do not use fabricated
determination IDs, bypass G-05 or add a permissive runtime fallback.

Prove that unchanged, properly sourced executed principal can close,
including after the native borrower-rights notice. Prove that a new
candidate and a new executed amount cannot make an older determination
sufficient, even when both new amounts match. Check a wrong-request,
missing or stale executed record and preserve the separate appraisal duty.

## Resume notes

The sandbox stalls in the HTTP test client. The host must run the exact gate,
including the unchanged compliance-file and HPML API tests. The focused local
tests cover the evaluated fact version, same-request executed terms, and the
closing-time cutoff. The shared closing fixture now uses the pricing service
and the AR-05 rule to produce its matching evidence.
