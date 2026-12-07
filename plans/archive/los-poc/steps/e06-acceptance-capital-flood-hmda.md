---
id: e06-acceptance-capital-flood-hmda
status: done
depends_on: [e00-wave-acceptance]
touches:
  - tests/acceptance/test_at_15.py
  - tests/acceptance/test_at_18.py
  - tests/acceptance/test_at_19.py
  - tests/acceptance/test_at_22.py
  - tests/acceptance/conftest.py
  - src/los/rules/**
  - src/los/workflow/**
  - src/los/deadlines/**
  - src/los/services/**
  - src/los/notices/**
  - src/los/calc/**
  - src/los/reports/**
  - src/los/db/**
  - src/los/facts.py
  - src/los/params.py
  - src/los/calendars.py
  - src/los/monitoring.py
  - src/los/retention.py
  - src/los/controls.py
  - src/los/runtime.py
  - src/los/catalog.py
  - tests/rules/**
  - tests/workflow/**
  - tests/deadlines/**
  - tests/services/**
  - tests/notices/**
  - tests/calc/**
  - tests/reports/**
  - tests/db/**
  - tests/test_*.py
  - data/reference/**
  - data/seed/**
  - src/los/operations/**
  - tests/api/**
  - tests/operations/**
  - docs/spec/issues/e06-acceptance-capital-flood-hmda-*.md
lane: integration
gate: python3 scripts/dev.py test tests/acceptance/test_at_15.py tests/acceptance/test_at_18.py tests/acceptance/test_at_19.py tests/acceptance/test_at_22.py && python3 scripts/trace.py require AT-15 AT-18 AT-19 AT-22 && python3 scripts/dev.py check
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/acceptance.json --step e06-acceptance-capital-flood-hmda && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T23:07:10Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Acceptance tests of HVCRE, flood, the HMDA register and restricted data

The acceptance tests of specification section 11 prove the product end to end: load a scenario, do the `When` through the services, assert the `Then`. On the first attempt a script copies the batch drafts into place. If the gate passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the test files in your worktree can be drafts. Do not trust them. Notes from the drafter are in `plans/los-poc/drafts/acceptance/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11, tests AT-15, AT-18, AT-19, AT-22, and each rule, deadline and gate that they name.
- The scenario folders in `data/seed/` and their `README.md` files.
- `src/los/services/` and `tests/conftest.py` (the fixture `seeded_rt`).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- One file for each test: `tests/acceptance/test_at_15.py`, `tests/acceptance/test_at_18.py`, `tests/acceptance/test_at_19.py`, `tests/acceptance/test_at_22.py`. Each file has `pytestmark = pytest.mark.spec("AT-nn")` with its own ID, a docstring that quotes the Given, When and Then of the specification, and one test function for each case of the Then (the `At ...:` variants are separate functions or parameters).
- Use the fixture `seeded_rt` and the scenario IDs. Do the `When` through service functions (`los.services`, and the process functions that are one user action: `record_decision`, `consummate`, `release_disbursement`, `book`). Do not write to the fact table or the event table directly, except to set the clock. A helper that several files need goes in `tests/acceptance/conftest.py` (keep what is there).
- Assert the exact dates, amounts and outcomes of the specification. A date is a `datetime.date`, an amount is a `Decimal`.
- AT-15: assert the required coverage against the NFIP limit of the parameter table, and that G-05 is blocked until the policy event and the N-06 receipt are on file.
- AT-22: record monitoring information as a compliance user; then as an underwriter call the function that builds the data of the decision screen (or, if the web application exists in your worktree, get the decision page with the test client) and assert that no value is in it; call `los.monitoring.read` as the underwriter and assert the refusal and the access log row.
- If a test of this step fails because the code is wrong, repair the code in the smallest way, and add a unit test for the fault beside the tests of that module. If it fails because the specification is wrong, silent or unclear, do not bend the code: write an issue file and build the more restrictive reading. Never change a test of the specification's own numbers to make it pass.

## Do not change

- The specification.
- The numbers of the acceptance tests.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- e01 and e02: the scenarios.
- e00-wave-acceptance: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AT-15 AT-18 AT-19 AT-22` passes.
- Each `Then` of each test is asserted, including the second case where the specification gives one.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say for each test if the batch draft passed as it was, was repaired, or was replaced, and list each code fault that you repaired.

## Resume notes

(none)
