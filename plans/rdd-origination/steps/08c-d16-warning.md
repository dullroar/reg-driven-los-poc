---
id: 08c-d16-warning
status: done
depends_on: [07f-setting-binding]
touches:
  - src/los/suite_data.py
  - tests/test_suite_projection.py
  - docs/rdd-mapping.csv
lane: none
gate: python3 scripts/project_rdd.py --check && python3 scripts/check_rdd_coverage.py --inventory && python3 scripts/check_parameters.py && python3 scripts/dev.py test tests/test_suite_projection.py tests/rules/test_ar15.py tests/acceptance/test_at_12.py
requirements: [R1, R5]
claimed_by: claude sonnet
claimed_at: "2026-12-15T00:40:49Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Project the D16 internal lending-limit warning

Read [08a](08a-farm-policy.md) and D16 in the [lender decision record](../reference/lender-decisions.md). This step owns the fictional lender's P-9 warning. The month-end base, legal limit and portfolio proof stay with 08a. This step can proceed while 08a waits for evidence.

Add `policy.native.internal_hold_limit_pct` to the existing checked projection of the base parameters. Use the released `native-internal-hold-limit-pct` row, effective January 1, 2026. Validate the metadata, effective dates, known status and decimal percentage. Reject values outside 0 to 100 percent. The released value is 10 percent and agrees with the checked-in CSV. Keep the normal dated parameter reader and local approval behavior. Preserve the legal limit, attribution and warning comparisons.

Change only this setting in a disposable copy of the release. Prove that the projected value reaches the existing AR-15 rule and changes its warning at the correct effective date. Include the lower-bound branch or show that it and the complete-exposure branch read the same projected value. Check that the lending-limit outcome and amount do not change. Prove that a malformed or unsupported setting cannot replace the checked parameter. Keep AT-12 and existing assertions intact.

Map only the two native inventory rows for this parameter, with the existing reader and the new test. The registry decision-evidence row can cite the same proof. Preserve the immutable inventory identities and the other holds. Run the exact gate.

## Resume notes

The Sonnet review of 08a identified a March-only base. This step uses the separate ongoing P-9 release row and leaves the original 08a gate and scope in place.
