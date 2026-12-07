---
id: b10-ar10-eligibility-class
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar10_eligibility_class.py
  - tests/rules/test_ar10.py
  - data/reference/attributes.d/b10-ar10-eligibility-class.csv
  - data/reference/parameters/b10-ar10-eligibility-class.csv
  - docs/spec/issues/b10-ar10-eligibility-class-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-10 && python3 scripts/check_rule_reads.py src/los/rules/ar10_eligibility_class.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b10-ar10-eligibility-class && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:56:00Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-10: Eligibility class

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-10; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-10.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar10_eligibility_class.py`: the function `eligibility_class(ctx, application_id)` with `@rule("AR-10", subject="application", depends_on=("AR-01",))` and `@implements("AR-10", "083", "084", "088", "089")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `farmer_rancher_aquatic`, `processing_marketing`, `farm_related_service`, `rural_home`, `ineligible`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `party_id` (the principal applicant); `finance_scope` (text or empty; for `farm_related_service`: `all_farm_related_activities` or `service_activities_only`); `path` (text: which test passed, for example `owns_agricultural_land`, `pm_majority_owned`, `pm_minority_with_control`, `pm_25_20_representation`, `pm_direct_extension`); `denial_reason` (`ineligible_borrower_part_613` when ineligible, else empty). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the principal applicant (architecture section 9) and its `party`: `party_kind`, `citizenship_status` or `formation_jurisdiction`, `owns_agricultural_land`, `produces_agricultural_products`, the `pm_` facts, `furnishes_farm_related_services`, `farm_related_service_income_share`, `other_fcs_rural_home_loan`; for the rural home test: each collateral of each credit request: `residential_units`, `occupancy`, `population_of_place`, `moderately_priced`; parameters: `rural_area_max_population`, `farm_related_service_income_pct`.
- Logic: Person test first: an individual needs `citizenship_status` in `us_citizen`, `permanent_resident`, `qualifying_visa`; a legal entity needs `formation_jurisdiction` in `us_federal`, `us_state`, `tribal`. A failed person test gives `ineligible`.
- Logic: Then try the classes in the order of the table in the specification. The first class whose test passes is the outcome. Read the facts of a class only when the classes before it failed. A class test with a required fact that is absent or `Unknown` gives `indeterminate` (do not skip to the next class).
- Logic: Farmer: `owns_agricultural_land` is `Y` or `produces_agricultural_products` is `Y`. Both must be known `N` to fail.
- Logic: Processing or marketing (12 CFR 613.3010(a)): `pm_direct_extension_of_eligible_operation` `Y`; or ownership over 0.5; or ownership at or below 0.5 with `pm_eligible_voting_or_management_control` `Y`; or ownership at or above 0.25 with throughput at or above 0.2 and `pm_board_or_management_representation` `Y`. A party with no `pm_` fact at all is not a processing or marketing applicant: the class fails with no missing fact.
- Logic: Farm-related service: `furnishes_farm_related_services` is `Y` (absent counts as not this class). The scope is `all_farm_related_activities` when the income share is over the parameter, else `service_activities_only`.
- Logic: Rural home: the applicant is an individual; one collateral is a single unit with `occupancy` `principal_residence`, `population_of_place` at or below the parameter and `moderately_priced` `Y`; `other_fcs_rural_home_loan` is `N`. With no dwelling collateral the class fails with no missing fact.
- Logic: The rule lists AR-01 as a dependency for the engine order only.
- `Result.cites`: 12 CFR 613.3000, 613.3010, 613.3020, 613.3030. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar10.py`: `pytestmark = pytest.mark.spec("AR-10")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-10", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) A citizen who owns agricultural land: farmer. (2) An LLC formed under state law that produces: farmer. A foreign entity: ineligible. (3) An individual with `citizenship_status` `other`: ineligible. (4) Each of the four processing or marketing paths, and one case that fails all (ownership 0.24). (5) Ownership exactly 0.5 with control; throughput 0.19 and 0.20. (6) Farm-related service with income share 0.50 (service activities only) and 0.51 (all activities). (7) Rural home: population 2500 passes and 2501 fails; another FCS rural home loan fails; not moderately priced fails. (8) No test passes: `ineligible` with the denial reason. (9) `owns_agricultural_land` `Unknown` and no production fact: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b10-ar10-eligibility-class.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b10-ar10-eligibility-class-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-10` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require AR-10 && python3 scripts/check_rule_reads.py src/los/rules/ar10_eligibility_class.py`. Result: pass (506 tests), 2026-12-04.

The batch draft was repaired. Two fixes: one line was too long (E501), and the test `PARAMS` lacked the three `pm_` parameters. The module and the parameter file (`pm_majority_ownership_pct`, `pm_minority_ownership_pct`, `pm_minority_throughput_pct`) are as drafted. Function: `eligibility_class(ctx, application_id)`. The principal applicant is the notice recipient, else the first applicant or borrower in ID order.

## Resume notes

(none)
