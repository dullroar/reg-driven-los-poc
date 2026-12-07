---
id: e02-seed-agricultural
status: done
depends_on: [c20-spec-revision-1, a06a-loader-expected, a06b-test-seed-fixture]
touches:
  - data/seed/s02-ag-operating-llc/*
  - data/seed/s03-farm-real-estate/*
  - data/seed/s04-ybs-family/*
  - data/seed/s05-lending-limit-group/*
  - data/seed/s07-denied-review/*
  - data/seed/s08-hvcre-facility/*
  - tests/seed/test_scenarios_agricultural.py
  - docs/spec/issues/e02-seed-agricultural-*.md
lane: none
gate: python3 scripts/dev.py test tests/seed/test_scenarios_agricultural.py && python3 scripts/dev.py check && python3 scripts/check_context.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T22:40:47Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the agricultural and commercial scenarios

The scenarios of agricultural and commercial credit: the Farm Credit side of the specification.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11 (the acceptance tests that the scenarios serve) and the rules that each scenario shows.
- `src/los/db/loader.py` (the shape of a scenario folder) and `data/seed/s01-rural-home/` (the first scenario).
- The step files `plans/los-poc/steps/b*-ar*.md`: the facts that each rule reads.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- A scenario is a folder `data/seed/<name>/` with one CSV file for each entity, a `README.md` (the story in five to ten lines: who asks for what, which rules and acceptance tests the scenario shows, what a demonstration should point at) and `expected.csv` (`rule_id,subject_id,outcome`: the outcome that each rule must give after the load).
- Demonstration data only: invented names; no real person, farm or company. A tax ID uses the form `000-00-NNNN` (never a valid number). Email addresses end with `@example.com`; phone numbers use `555-01NN`. Addresses use real county codes of the chartered territory and invented streets.
- Use short readable IDs with the scenario number as a prefix (`s02-app`, `s02-p-llc`, `s02-cr-operating`). Dates are near 2027-03-01. The data states the situation just before the `When` of its acceptance tests, so that a test, or a person at a demonstration, does the `When` and sees the `Then`.
- `s02-ag-operating-llc`: an agricultural operating loan to an LLC that is closely held, with stock purchase and an origination fee (AT-06: Regulation Z exempt, EIR disclosure required, no Loan Estimate deadlines).
- `s03-farm-real-estate`: an agricultural real estate loan with a first lien on a farm that includes the farmhouse; transaction value 250000.00 (AT-07, AT-14).
- `s04-ybs-family`: two primary obligors with gross cash farm income of 200000.00 and 160000.00, a guarantor with 900000.00, and one signer born on 1991-06-15 (AT-10, AT-11). Set `expected_closing_date` to 2027-06-14.
- `s05-lending-limit-group`: borrower A with existing exposure, a related entity B of which A owns 0.30 of the voting stock with the control condition met, so that the total with attributed loans is 27500000.00; a new request of 3000000.00 (AT-12, AT-13). The parameter `lending_limit_base` must be 200000000.00 for these numbers: if `data/reference/parameters/base.csv` has another value, do not change it; the acceptance test sets the base through the parameter change service on the test database, and the README says so.
- `s07-denied-review`: an application that was denied, with the notice of action received on 2027-04-05 (AT-16, AT-17). Build the state with seed facts and say in the README which events the acceptance test records.
- `s08-hvcre-facility`: a construction loan for a commercial facility: 2000000.00, as-completed value 4000000.00, 500000.00 contributed, made in 2026 (AT-18).
- `tests/seed/test_scenarios_agricultural.py`: for each scenario of this step: load all seed folders into a new database, run the rules for the scenario's applications, and compare each row of `expected.csv` with the current determination. Also assert that no determination of the scenario is `indeterminate` unless `expected.csv` says so.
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

Gate passed on 2026-12-04: scenario tests (18 passed), `python3 scripts/dev.py check` (exit 0) and `python3 scripts/check_context.py` (ok).

Decision: `tests/seed/test_scenarios_agricultural.py` loads `data/seed` itself with `load_seed`, because the shared `seeded_rt` fixture now loads `tests/fixtures/seed/`.

## Resume notes

Reopened by the orchestrator on 2026-12-04 (second time). Your diagnosis was right: tests of earlier steps assumed that `data/seed` holds only the first `s01`. Step `a06b-test-seed-fixture` moved those tests to a fixed copy in `tests/fixtures/seed/`. Now only the tests in `tests/seed/` and one load test read `data/seed`. Your work is on the tag `keep/e02-seed-agricultural`. Restore it: `git checkout keep/e02-seed-agricultural -- data/seed tests/seed docs/spec/issues` (only the paths in `touches`; skip a path that the tag does not have). Then run the gate. If a test outside `touches` still fails because of the seed, write its name here and stop as blocked; do not change it. Do not change `tests/fixtures/seed/`.
