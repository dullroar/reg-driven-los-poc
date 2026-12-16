---
id: 10b-scorecard-projection
status: done
depends_on: [08d-d16-warning-proof]
touches:
  - src/los/suite_data.py
  - tests/test_suite_projection.py
  - tests/services/test_scorecard.py
  - docs/rdd-mapping.csv
lane: none
gate: python3 scripts/project_rdd.py --check && python3 scripts/check_rdd_coverage.py --inventory && python3 scripts/check_parameters.py && python3 scripts/dev.py test tests/test_suite_projection.py tests/services/test_scorecard.py tests/api/test_scorecard.py
requirements: [R1]
claimed_by: claude sonnet
claimed_at: "2026-12-15T00:45:51Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Project the released fictional scorecard settings

Read [10-controls](10-controls.md) and institution decision P-15. Project the four `policy.native.scorecard_*` settings into `data/reference/parameters/d04-scorecard.csv` from the checked LOS projection. Reuse the dated CSV projection logic where it fits. Confirm format, scope, review-date selector, units, known window and value types. Preserve exact amounts, applicable dates and local approved parameter versions. Keep the real tracked CSV equal to the supplied release output. Leave other score settings for their own steps.

Prove with a disposable release that the enabled flag, amount ceiling and both score cutoffs each change the existing scorecard recommendation. Use the normal service reader and preserve the roles and the independent credit decision. Verify that a missing or malformed setting cannot replace the checked data. Keep the existing recommendation, role and approval assertions. Map the four owned native inventory rows to the exact reader and executed mutation checks. Keep other held rows and ledger identities intact.

## Resume notes

None yet.
