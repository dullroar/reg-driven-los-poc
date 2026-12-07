---
id: s01-flood-escrow
status: done
depends_on: []
touches:
  - src/los/rules/engine.py
  - src/los/rules/ar16_flood.py
  - src/los/notices/content.py
  - tests/rules/test_ar16.py
  - tests/rules/test_engine.py
  - tests/notices/test_n04_n11.py
  - tests/acceptance/test_at_15.py
  - docs/spec/issues/systest-s01-flood-escrow.md
lane: flood
gate: python3 scripts/dev.py test tests/rules tests/notices tests/acceptance/test_at_15.py && python3 scripts/check_issues.py && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:22:03Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Record the escrow result of AR-16, so that N-07 can go out and DL-29 can be met

## The finding (SYS-D01, high)

Case EC-13 takes a 400,000 home loan in flood zone AE. AR-16 gives `designated_loan` and its rationale says "Escrow of the premiums is required". Then `notices.send` for N-07 (flood escrow notice) answers 422: "The notice needs flood_determination.escrow_required ... It is not on file." The catalog (`data/reference/attributes.csv`) says that `flood_determination.escrow_required` is class D, "Set by AR-16". Nothing sets it. So DL-29 is never met, and gate G-05 blocks every designated loan with escrow for ever.

## Read first

- Specification section 5, AR-16, and section 7.2, DL-29. Section 8, N-07.
- `src/los/rules/ar16_flood.py` (the escrow test and the `details` of its result).
- `src/los/rules/engine.py` (`run_rules`: where a determination is stored).
- `src/los/services/facts.py`, function `_derive_farm_income`: the pattern for a system-derived fact (`source="system_derived"`, `verification_status="derived"`, a change reason).

## Change

- Write a test first: after the rules run on a designated loan that needs escrow, `flood_determination.escrow_required` of the latest flood determination is `true`, and N-07 renders. For a designated loan with an escrow exemption (for example an agricultural purpose) it is `false`. When AR-16 is not `designated_loan`, the fact is not `true`.
- When the engine stores an AR-16 determination, record `escrow_required` on the latest flood determination of the collateral, as a system-derived fact, from the result of AR-16. Do not record it again when the value did not change. Keep rules pure: the rule returns the value in `details`, and the engine writes the fact.
- If AR-16 is `indeterminate`, record `Unknown`, never `false`.
- Extend `tests/acceptance/test_at_15.py` so that it sends N-07 and sees DL-29 met.

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- N-07 can be sent for the loan of case EC-13, and DL-29 is met after it is sent.
- The gate passes.

## Record

2026-12-07. The gate passed: `python3 scripts/dev.py test tests/rules tests/notices tests/acceptance/test_at_15.py && python3 scripts/check_issues.py && python3 scripts/dev.py check`. Results: 700 tests, 66 issue files with 0 problems, then lint and 1818 tests.

Decisions that later steps need:

- `engine.run_rules` writes `flood_determination.escrow_required` after it stores a new AR-16 determination (`_FACT_WRITERS`). All the links of a collateral count: one designated loan with escrow gives `true`, else one `indeterminate` gives `Unknown`, else `false`.
- `ar16_flood.latest_determination_id` finds the latest flood determination. The engine and N-07 use it. N-06 did not change.
- N-07 names each property of the credit request that needs the escrow.
- A database that already holds an AR-16 determination gets the value only when that determination changes.
- `escrow_exception_basis` is still not written. See `docs/spec/issues/systest-s01-flood-escrow.md`.
- Case EC-13 did not run through the HTTP API in this step. `tests/acceptance/test_at_15.py` proves that N-07 goes out and that DL-29 is met. Step `v01-system-retest` runs the case.

## Resume notes

(none)
