---
id: b12-ar12-territory
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar12_territory.py
  - tests/rules/test_ar12.py
  - data/reference/attributes.d/b12-ar12-territory.csv
  - data/reference/parameters/b12-ar12-territory.csv
  - docs/spec/issues/b12-ar12-territory-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-12 && python3 scripts/check_rule_reads.py src/los/rules/ar12_territory.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b12-ar12-territory && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:56:26Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-12: Territory

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-12; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-12.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar12_territory.py`: the function `territory(ctx, application_id)` with `@rule("AR-12", subject="application", depends_on=())` and `@implements("AR-12", "090")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `in_territory`, `notice_required`, `concurrence_required`, `board_policy_required`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `headquarters_county` (text); `operations_counties` (sorted list); `outside_counties` (sorted list); `record_on_file` (bool: the fact that the outcome needs is recorded: `territory_notice_sent_on`, `territory_concurrence_received_on` or `territory_board_policy_basis`; true for `in_territory`). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the principal applicant and its `address` children: `address_type`, `county_fips`; `application`: `territory_notice_sent_on`, `territory_concurrence_received_on`, `territory_board_policy_basis` (each with `default=None`); parameter `chartered_territory` (a set of 5-digit county codes).
- Logic: Headquarters: the address with `address_type` `headquarters`; for an individual with none, the `residence` address. Operations: each address with `address_type` `operations`; with none, the headquarters is the one operation. No usable address: `indeterminate` (read `county_fips` without a default).
- Logic: All operations inside: `in_territory`, where the applicant lives does not matter. All operations outside: `board_policy_required`. Some inside and some outside: `notice_required` when the headquarters is inside, `concurrence_required` when it is outside.
- Logic: The rule reports only if the record is on file. Gate G-03 and deadline DL-33 decide what that blocks.
- `Result.cites`: 12 CFR 614.4070(a), (b), (c). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar12.py`: `pytestmark = pytest.mark.spec("AR-12")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-12", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) All inside with a residence outside: `in_territory`. (2) Headquarters inside, one operation outside: `notice_required`, and `record_on_file` follows the notice date. (3) Headquarters outside, one operation inside: `concurrence_required`. (4) All outside: `board_policy_required`. (5) An individual with only a residence address inside: `in_territory`. (6) No address: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b12-ar12-territory.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b12-ar12-territory-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-12` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate (`python3 scripts/dev.py check && python3 scripts/trace.py require AR-12 && python3 scripts/check_rule_reads.py src/los/rules/ar12_territory.py`) passed on 2026-12-04.
The batch draft was repaired: `headquarters_county` now shows the residence county for an individual with no headquarters address, also when all operations are inside or all outside.

## Resume notes

(none)
