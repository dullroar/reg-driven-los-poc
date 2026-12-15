---
id: 08d-d16-warning-proof
status: done
depends_on: [08c-d16-warning]
touches:
  - tests/test_suite_projection.py
lane: none
gate: python3 scripts/check_rdd_coverage.py --inventory && python3 scripts/dev.py test tests/test_suite_projection.py tests/rules/test_ar15.py tests/acceptance/test_at_12.py
requirements: [R1, R5]
claimed_by: claude sonnet
claimed_at: "2026-12-15T00:42:38Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Exercise the warning when some exposure is missing

At `d2e01e1a`, the added lower-bound case supplies one borrower with
complete exposure. No missing fact invokes the lower-bound branch.
Use the existing missing-second-borrower pattern in `tests/rules/test_ar15.py`
to drive that branch with the projected P-9 value. Assert the lower-bound marker,
the missing borrower fact, the unchanged legal result and the warning change
between the released threshold and the synthetic threshold for the same facts.
Keep the complete-exposure and malformed-row checks. Correct the misleading
comments and remove the fixed count of all exported files from the warning test.
Change only projection tests. Keep the function named by the warning inventory.

## Resume notes

The driver passed 82 tests for 08c. Lead review found the test-path gap.
