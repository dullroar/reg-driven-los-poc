---
id: e01-seed-consumer
status: done
depends_on: [c20-spec-revision-1, a06a-loader-expected, a06b-test-seed-fixture]
touches:
  - data/seed/s01-rural-home/*
  - data/seed/s10-hpml-purchase/*
  - data/seed/s06-flood-home/*
  - data/seed/s09-hmda-home/*
  - tests/seed/test_scenarios_consumer.py
  - docs/spec/issues/e01-seed-consumer-*.md
lane: none
gate: python3 scripts/dev.py test tests/seed/test_scenarios_consumer.py && python3 scripts/dev.py check && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T22:42:04Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the consumer scenarios: rural home, higher-priced purchase, flood, HMDA

Demonstration data is also test data. Each scenario is a small story that puts a set of rules to work. This step writes the scenarios of consumer credit.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11 (the acceptance tests that the scenarios serve) and the rules that each scenario shows.
- `src/los/db/loader.py` (the shape of a scenario folder) and `data/seed/s01-rural-home/` (the first scenario).
- The step files `plans/los-poc/steps/b*-ar*.md`: the facts that each rule reads.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- A scenario is a folder `data/seed/<name>/` with one CSV file for each entity, a `README.md` (the story in five to ten lines: who asks for what, which rules and acceptance tests the scenario shows, what a demonstration should point at) and `expected.csv` (`rule_id,subject_id,outcome`: the outcome that each rule must give after the load).
- Demonstration data only: invented names; no real person, farm or company. A tax ID uses the form `000-00-NNNN` (never a valid number). Email addresses end with `@example.com`; phone numbers use `555-01NN`. Addresses use real county codes of the chartered territory and invented streets.
- Use short readable IDs with the scenario number as a prefix (`s02-app`, `s02-p-llc`, `s02-cr-operating`). Dates are near 2027-03-01. The data states the situation just before the `When` of its acceptance tests, so that a test, or a person at a demonstration, does the `When` and sees the `Then`.
- `s01-rural-home` (complete the scenario of step a06; keep its IDs): a consumer rural home purchase by one individual, with five of the six TRID elements on file and the property address not yet received (AT-01 to AT-05, AT-21, AT-22). Give it a second applicant-free variant only if a test needs one.
- `s10-hpml-purchase`: a first-lien, conforming, closed-end purchase of a principal dwelling by a consumer, rate set on 2027-03-01, fixed 30 years, note terms that give an APR of 8.050 against the APOR 6.550 (state the APR as a derived seed fact with the source `system_derived`, so that the scenario does not depend on the APR arithmetic); the seller acquired the home 85 days before the contract for 200000.00 and the contract price is 220001.00 (AT-08, AT-09).
- `s06-flood-home`: a consumer home loan of 400000.00 on a building in a special flood hazard area in a participating community, with a completed determination and no policy yet (AT-15).
- `s09-hmda-home`: a reportable home purchase with a final action on 2027-02-10 (denied), with the facts that a register row needs (AT-19). Monitoring information is restricted: do not put it in a seed CSV; the acceptance test records it through `los.monitoring.record`.
- `tests/seed/test_scenarios_consumer.py`: for each scenario of this step: load all seed folders into a new database, run the rules for the scenario's applications, and compare each row of `expected.csv` with the current determination. Also assert that no determination of the scenario is `indeterminate` unless `expected.csv` says so.
- If a test of this step fails because the code is wrong, repair the code in the smallest way, and add a unit test for the fault beside the tests of that module. If it fails because the specification is wrong, silent or unclear, do not bend the code: write an issue file and build the more restrictive reading. Never change a test of the specification's own numbers to make it pass.

## Do not change

- The other scenario folders.
- `data/seed/00-institution/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a06-loader: the loader and `s01-rural-home`.
- The rules, the engine and the services of groups b and c.

## Done when

- Each scenario loads with `los load` and gives its expected outcomes.
- `python3 scripts/check_context.py` passes (it scans for personal data).
- The gate passes.

## Record

Gate on 2026-12-04: `python3 scripts/dev.py test tests/seed/test_scenarios_consumer.py` (10 passed), `python3 scripts/dev.py check` (1602 passed) and `python3 scripts/check_context.py` (ok). The work was restored from the tag `keep/e01-seed-consumer`. The scenarios are `s01-rural-home`, `s10-hpml-purchase`, `s06-flood-home` and `s09-hmda-home`. An issue file is in `docs/spec/issues/e01-seed-consumer-ar14-consumer-loan.md`.

## Resume notes

Reopened by the orchestrator on 2026-12-04 (second time). Your diagnosis was right: tests of earlier steps assumed that `data/seed` holds only the first `s01`. Step `a06b-test-seed-fixture` moved those tests to a fixed copy in `tests/fixtures/seed/`. Now only the tests in `tests/seed/` and one load test read `data/seed`. Your work is on the tag `keep/e01-seed-consumer`. Restore it: `git checkout keep/e01-seed-consumer -- data/seed tests/seed docs/spec/issues` (only the paths in `touches`; skip a path that the tag does not have). Then run the gate. If a test outside `touches` still fails because of the seed, write its name here and stop as blocked; do not change it. Do not change `tests/fixtures/seed/`.
