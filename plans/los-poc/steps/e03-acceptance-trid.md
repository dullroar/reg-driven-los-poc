---
id: e03-acceptance-trid
status: done
depends_on: [e00-wave-acceptance]
touches:
  - tests/acceptance/test_at_01.py
  - tests/acceptance/test_at_02.py
  - tests/acceptance/test_at_03.py
  - tests/acceptance/test_at_04.py
  - tests/acceptance/test_at_05.py
  - tests/acceptance/test_at_21.py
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
  - docs/spec/issues/e03-acceptance-trid-*.md
lane: integration
gate: python3 scripts/dev.py test tests/acceptance/test_at_01.py tests/acceptance/test_at_02.py tests/acceptance/test_at_03.py tests/acceptance/test_at_04.py tests/acceptance/test_at_05.py tests/acceptance/test_at_21.py && python3 scripts/trace.py require AT-01 AT-02 AT-03 AT-04 AT-05 AT-21 && python3 scripts/dev.py check
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/acceptance.json --step e03-acceptance-trid && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T22:55:52Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Acceptance tests of the TRID timing and fee rules

The acceptance tests of specification section 11 prove the product end to end: load a scenario, do the `When` through the services, assert the `Then`. On the first attempt a script copies the batch drafts into place. If the gate passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the test files in your worktree can be drafts. Do not trust them. Notes from the drafter are in `plans/los-poc/drafts/acceptance/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11, tests AT-01, AT-02, AT-03, AT-04, AT-05, AT-21, and each rule, deadline and gate that they name.
- The scenario folders in `data/seed/` and their `README.md` files.
- `src/los/services/` and `tests/conftest.py` (the fixture `seeded_rt`).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- One file for each test: `tests/acceptance/test_at_01.py`, `tests/acceptance/test_at_02.py`, `tests/acceptance/test_at_03.py`, `tests/acceptance/test_at_04.py`, `tests/acceptance/test_at_05.py`, `tests/acceptance/test_at_21.py`. Each file has `pytestmark = pytest.mark.spec("AT-nn")` with its own ID, a docstring that quotes the Given, When and Then of the specification, and one test function for each case of the Then (the `At ...:` variants are separate functions or parameters).
- Use the fixture `seeded_rt` and the scenario IDs. Do the `When` through service functions (`los.services`, and the process functions that are one user action: `record_decision`, `consummate`, `release_disbursement`, `book`). Do not write to the fact table or the event table directly, except to set the clock. A helper that several files need goes in `tests/acceptance/conftest.py` (keep what is there).
- Assert the exact dates, amounts and outcomes of the specification. A date is a `datetime.date`, an amount is a `Decimal`.
- AT-01 to AT-04 use `s01-rural-home`: receive the sixth element on Monday 2027-03-01, mail the Loan Estimate on 2027-03-04, deliver or mail the Closing Disclosure, receive a corrected disclosure. Assert the deadline rows and `earliest_consummation_date`.
- AT-05: also assert the class O warning row and that it is not shown as the legal deadline.
- AT-21: an appraisal fee is refused with a G-01 blocker; a credit report fee is accepted.
- If a test of this step fails because the code is wrong, repair the code in the smallest way, and add a unit test for the fault beside the tests of that module. If it fails because the specification is wrong, silent or unclear, do not bend the code: write an issue file and build the more restrictive reading. Never change a test of the specification's own numbers to make it pass.

## Do not change

- The specification.
- The numbers of the acceptance tests.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- e01 and e02: the scenarios.
- e00-wave-acceptance: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AT-01 AT-02 AT-03 AT-04 AT-05 AT-21` passes.
- Each `Then` of each test is asserted, including the second case where the specification gives one.
- The gate passes.

## Record

Gate: the command in the front matter. Result: pass (13 acceptance tests, trace require ok, 1633 tests in `check`). Date: 2026-12-04.

- The six batch drafts (AT-01 to AT-05, AT-21) passed as they were.
- Fault 1: the fixture `seeded_rt` of `tests/conftest.py` loads the frozen copy `tests/fixtures/seed/`, which has no pricing terms. Fix: `tests/acceptance/conftest.py` overrides `seeded_rt` and loads the full `data/seed/`. Later acceptance steps can use the same fixture.
- Fault 2: `data/seed/s01-rural-home/credit_request.csv` had no `first_payment_date` and no `maturity_date`. The N-08 summary sheet needs both. Added: 2027-05-01 and 2057-04-01.
- No code fault in `src/`.

## Resume notes

(none)
