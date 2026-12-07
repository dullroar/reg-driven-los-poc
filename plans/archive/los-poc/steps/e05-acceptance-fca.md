---
id: e05-acceptance-fca
status: done
depends_on: [e00-wave-acceptance]
touches:
  - tests/acceptance/test_at_10.py
  - tests/acceptance/test_at_11.py
  - tests/acceptance/test_at_12.py
  - tests/acceptance/test_at_13.py
  - tests/acceptance/test_at_14.py
  - tests/acceptance/test_at_16.py
  - tests/acceptance/test_at_17.py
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
  - docs/spec/issues/e05-acceptance-fca-*.md
lane: integration
gate: python3 scripts/dev.py test tests/acceptance/test_at_10.py tests/acceptance/test_at_11.py tests/acceptance/test_at_12.py tests/acceptance/test_at_13.py tests/acceptance/test_at_14.py tests/acceptance/test_at_16.py tests/acceptance/test_at_17.py && python3 scripts/trace.py require AT-10 AT-11 AT-12 AT-13 AT-14 AT-16 AT-17 && python3 scripts/dev.py check
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/acceptance.json --step e05-acceptance-fca && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T23:05:15Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Acceptance tests of the Farm Credit rules and credit review

The acceptance tests of specification section 11 prove the product end to end: load a scenario, do the `When` through the services, assert the `Then`. On the first attempt a script copies the batch drafts into place. If the gate passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the test files in your worktree can be drafts. Do not trust them. Notes from the drafter are in `plans/los-poc/drafts/acceptance/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11, tests AT-10, AT-11, AT-12, AT-13, AT-14, AT-16, AT-17, and each rule, deadline and gate that they name.
- The scenario folders in `data/seed/` and their `README.md` files.
- `src/los/services/` and `tests/conftest.py` (the fixture `seeded_rt`).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- One file for each test: `tests/acceptance/test_at_10.py`, `tests/acceptance/test_at_11.py`, `tests/acceptance/test_at_12.py`, `tests/acceptance/test_at_13.py`, `tests/acceptance/test_at_14.py`, `tests/acceptance/test_at_16.py`, `tests/acceptance/test_at_17.py`. Each file has `pytestmark = pytest.mark.spec("AT-nn")` with its own ID, a docstring that quotes the Given, When and Then of the specification, and one test function for each case of the Then (the `At ...:` variants are separate functions or parameters).
- Use the fixture `seeded_rt` and the scenario IDs. Do the `When` through service functions (`los.services`, and the process functions that are one user action: `record_decision`, `consummate`, `release_disbursement`, `book`). Do not write to the fact table or the event table directly, except to set the clock. A helper that several files need goes in `tests/acceptance/conftest.py` (keep what is there).
- Assert the exact dates, amounts and outcomes of the specification. A date is a `datetime.date`, an amount is a `Decimal`.
- AT-12: set `lending_limit_base` to 200000000.00 with the parameter change service (two users) before the test, and assert that the decision gate G-03 blocks at 3000000.00 and passes the limit item at 2500000.00.
- AT-16: also assert that the out-of-time request is on the event log and that no committee task exists.
- If a test of this step fails because the code is wrong, repair the code in the smallest way, and add a unit test for the fault beside the tests of that module. If it fails because the specification is wrong, silent or unclear, do not bend the code: write an issue file and build the more restrictive reading. Never change a test of the specification's own numbers to make it pass.

## Do not change

- The specification.
- The numbers of the acceptance tests.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- e01 and e02: the scenarios.
- e00-wave-acceptance: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AT-10 AT-11 AT-12 AT-13 AT-14 AT-16 AT-17` passes.
- Each `Then` of each test is asserted, including the second case where the specification gives one.
- The gate passes.

## Record

Gate: the full gate command of this file. Result: pass (14 acceptance tests, trace require ok, `dev.py check` 1664 passed). Date: 2026-12-04.

- AT-10, AT-11, AT-12, AT-13, AT-16, AT-17: the batch draft passed as it was.
- AT-14: repaired. For the second and third cases the test sets `depends_on_real_estate_rental` to `Y` on `s03-rs-1`, so the business-loan exemption does not apply. See `docs/spec/issues/e05-acceptance-fca-at14-business-exemption.md`.
- No code fault was repaired.

## Resume notes

(none)
