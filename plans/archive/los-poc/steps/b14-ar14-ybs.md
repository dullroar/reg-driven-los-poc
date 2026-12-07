---
id: b14-ar14-ybs
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar14_ybs.py
  - tests/rules/test_ar14.py
  - data/reference/attributes.d/b14-ar14-ybs.csv
  - data/reference/parameters/b14-ar14-ybs.csv
  - docs/spec/issues/b14-ar14-ybs-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-14 && python3 scripts/check_rule_reads.py src/los/rules/ar14_ybs.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b14-ar14-ybs && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:55:31Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-14: Young, beginning and small farmer flags

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-14; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-14.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar14_ybs.py`: the function `ybs(ctx, credit_request_id)` with `@rule("AR-14", subject="credit_request", depends_on=("AR-10",))` and `@implements("AR-14", "095", "096", "097", "098", "099", "100", "101", "102")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `ybs`, `not_ybs`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `young` (bool); `beginning` (bool); `small` (bool); `qualifying_party_ids` (list: the individuals tested for young and beginning); `primary_obligor_party_ids` (list); `aggregate_income` (text); `transaction_date` (ISO date). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the application of the credit request; each `application_party`: `role`, `liability`, `signs_note`; its `party`: `party_kind`, `date_of_birth`, `year_began_farming`, `closely_held`; `party_relationship` rows of an entity obligor: `relationship_type`, `material_influence`, and the parents `from_party`, `to_party`; the newest `financial_statement` of each primary obligor (by `period_end`): `gross_cash_farm_income`; the loan transaction date (architecture section 9); parameters: `ybs_young_max_age`, `ybs_beginning_max_years`, `ybs_small_max_income`.
- Logic: Primary obligors: rows with `signs_note` true and `liability` `primary`. A guarantor never counts, even when it signs. No primary obligor: `indeterminate`.
- Logic: Individuals to test: each primary obligor that is an individual. For a primary obligor that is a legal entity with `closely_held` `Y`: each individual on the `from_party` side of an `owns` relationship to the entity with `material_influence` `Y`. An entity that is not closely held adds nobody.
- Logic: Young: one tested individual has an age at the transaction date at or below the parameter. Age is in whole years: the birthday on the transaction date counts as reached.
- Logic: Beginning: one tested individual has `transaction year - year_began_farming` at or below the parameter.
- Logic: Small: the sum of `gross_cash_farm_income` of all primary obligors is under the parameter. The fact already holds only the party's share. If only an entity signs, its income is the sum.
- Logic: The three flags are independent. The outcome is `ybs` when one or more is true. The rule lists AR-10 as a dependency for the engine order only. The snapshot at booking freezes the result (another step).
- `Result.cites`: FCA YBS reporting guidance; 12 CFR 614.4165. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar14.py`: `pytestmark = pytest.mark.spec("AR-14")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-14", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-10 values: born 1991-06-15; transaction date 2027-06-14 gives young true (age 35); 2027-06-15 gives false (age 36). Do not use the `AT-10` mark. (2) AT-11 values: two primary obligors with 200000.00 and 160000.00 and a guarantor with 900000.00: small false, sum 360000.00. With 189999.99 and 160000.00: small true. Exactly 350000.00: false. (3) Began farming 10 years before: beginning true; 11 years: false. (4) A closely held LLC signs alone, with a 30-year-old owner with material influence: young true. The same owner without material influence: false. (5) An entity that is not closely held: young and beginning false. (6) A guarantor who is 25 years old does not make the loan young. (7) No statement for a primary obligor: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b14-ar14-ybs.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b14-ar14-ybs-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-14` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
