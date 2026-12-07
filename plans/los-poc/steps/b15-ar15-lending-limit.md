---
id: b15-ar15-lending-limit
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar15_lending_limit.py
  - tests/rules/test_ar15.py
  - data/reference/attributes.d/b15-ar15-lending-limit.csv
  - data/reference/parameters/b15-ar15-lending-limit.csv
  - docs/spec/issues/b15-ar15-lending-limit-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-15 && python3 scripts/check_rule_reads.py src/los/rules/ar15_lending_limit.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b15-ar15-lending-limit && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:56:06Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-15: Lending limit and attribution

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-15; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-15.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar15_lending_limit.py`: the function `lending_limit(ctx, application_id)` with `@rule("AR-15", subject="application", depends_on=())` and `@implements("AR-15", "044", "045")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `within_limit`, `over_limit`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `borrower_total` (text: the largest total among the borrowers, with the new commitment); `limit` (text); `available` (text: `limit - borrower_total`, can be negative); `attributed_party_ids` (sorted list); `by_party` (mapping: party ID to its total as text); `over_internal_hold_limit` (bool); `new_commitment` (text). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): each borrower row and its party: `existing_exposure` (default 0.00); `party_relationship` rows of each borrower: `relationship_type`, `ownership_pct`, `voting_pct`, `receipts_share_pct`, `control_condition_met`, with the parents `from_party`, `to_party`; the loan amount of each credit request of the application; parameters: `lending_limit_base`, `lending_limit_pct`, `internal_hold_limit_pct`, `attribution_control_ownership_pct`, `attribution_control_voting_pct`, `attribution_interdependence_pct`.
- Logic: For each borrower party A, a related party B is attributed when a relationship from A to B is: `guarantees` (A is liable for B's loans); `owns` with `ownership_pct` at or above the ownership parameter; `owns` or `controls_votes` with `voting_pct` at or above the voting parameter and `control_condition_met` `Y`; `supplies_receipts_to` with `receipts_share_pct` at or above the interdependence parameter; or `commingled_with` in either direction.
- Logic: Total of A = `existing_exposure` of A + `existing_exposure` of each attributed party (count a party once) + the new commitment (the sum of the loan amounts of the application).
- Logic: `limit` = `lending_limit_base * lending_limit_pct`. `over_limit` when the total of any borrower is over the limit. A total equal to the limit passes.
- Logic: `over_internal_hold_limit`: the largest total is over `lending_limit_base * internal_hold_limit_pct`. It does not change the outcome; the decision gate shows it as a warning.
- Logic: Liability attribution is to the extent of the liability, and the exclusions of 12 CFR 614.4358(b) reduce the total. The proof of concept assumes that `existing_exposure` is already net of exclusions and attributes a guaranteed party in full. Write an issue for both.
- Logic: A voting share at the threshold with `control_condition_met` `Unknown` gives `indeterminate`.
- `Result.cites`: 12 CFR 614.4350, 614.4353, 614.4358, 614.4359. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar15.py`: `pytestmark = pytest.mark.spec("AR-15")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-15", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-12 values: base 200000000.00, percent 0.15, existing total 27500000.00, new commitment 3000000.00: `over_limit` (30500000.00 over 30000000.00). New commitment 2500000.00: `within_limit`. Do not use the `AT-12` mark. (2) AT-13 values: A owns 0.30 of the voting stock of B and the control condition is met: B is attributed to A. Without the control condition: not attributed. (3) Ownership 0.50 attributes; 0.49 with no voting facts does not. (4) Receipts share 0.50 attributes; 0.49 does not. (5) A guarantee attributes. (6) A party that is related in two ways counts once. (7) The internal hold flag with a limit of 0.10. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b15-ar15-lending-limit.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b15-ar15-lending-limit-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-15` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
