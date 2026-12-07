---
id: s02-flood-coverage
status: done
depends_on: [s01-flood-escrow]
touches:
  - src/los/deadlines/conditions.py
  - src/los/workflow/gates/g05_g07.py
  - src/los/workflow/closing.py
  - tests/deadlines/test_conditions.py
  - tests/workflow/test_gates_g05_g07.py
  - tests/workflow/test_closing.py
  - tests/acceptance/test_at_15.py
  - docs/spec/issues/systest-s02-flood-coverage.md
lane: flood
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/acceptance/test_at_15.py && python3 scripts/check_issues.py && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:33:32Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Make the flood insurance condition compare the policy amount with the required coverage

## The finding (SYS-D02, high)

In case EC-13 the required coverage is 250,000 (AR-16: the lesser of the loan amount and the NFIP maximum, AT-15). With an NFIP policy of 150,000 on file, `deadlines.record_condition` with `flood_insurance_in_force` clears DL-28. No gate compares the policy amount with the required coverage. An under-insured designated loan can close.

## Read first

- Specification section 5, AR-16 (required coverage), section 7.2, DL-28, section 7.3, G-05 and G-06, and AT-15.
- `src/los/deadlines/conditions.py` (the plain events of the conditions).
- `src/los/workflow/gates/g05_g07.py` (the blockers of G-05 and G-06).
- `docs/spec/issues/h09-headless-scenario-derived-income-and-conditions.md` (why `record_condition` checks nothing).
- Step `s01` record: where `escrow_required` is now stored.

## Change

- Write tests first: (1) a 150,000 policy and the condition recorded give a G-05 blocker with a new code `G05_FLOOD_COVERAGE_SHORT` (spec ID `AR-16`) that names the required and the present amount; (2) a 250,000 policy clears it; (3) a policy whose `expiry_date` is before the consummation date does not count; (4) gate G-06 at the release checks the same.
- Sum the building coverage of the flood policies in force on the collateral. Compare it with the required coverage that the current AR-16 determination gives. Add the blocker to G-05 and G-06 when it is short. Leave the plain event of DL-28 as it is: the new blocker is the check.
- The specification does not say that the condition itself must compare the amounts. Write `docs/spec/issues/systest-s02-flood-coverage.md` (kind `gap`, status `deferred`, with a `## Resolution` that says what the code does now).

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- An under-insured designated loan is blocked at G-05 and G-06, and a fully insured one is not.
- The gate passes.

## Record

2026-12-07. The gate passed: `python3 scripts/dev.py test tests/deadlines tests/workflow tests/acceptance/test_at_15.py && python3 scripts/check_issues.py && python3 scripts/dev.py check`. Results: 342 tests, 68 issue files with 0 problems, then lint and 1846 tests.

Decisions that later steps need:

- The new blockers are `G05_FLOOD_COVERAGE_SHORT` and `G06_FLOOD_COVERAGE_SHORT` (spec ID `AR-16`). The text names the required and the present amount.
- G-05 uses the consummation date. G-06 uses the date of the release.
- A flood policy counts only with an effective date and an expiry date. A policy with no expiry date does not count. `tests/acceptance/test_at_15.py` now records an expiry date.
- A designated loan with no `required_coverage` blocks.
- The event of DL-28 did not change. `conditions.py` and `closing.py` did not change.
- The open points (two links on one collateral, a policy entered two times, private policy acceptance, outstanding principal) are in `docs/spec/issues/systest-s02-flood-coverage.md`.
- Case EC-13 did not run through the HTTP API in this step. Step `v01-system-retest` runs the case.

## Resume notes

(none)
