---
id: e04-acceptance-coverage
status: done
depends_on: [e00-wave-acceptance]
touches:
  - tests/acceptance/test_at_06.py
  - tests/acceptance/test_at_07.py
  - tests/acceptance/test_at_08.py
  - tests/acceptance/test_at_09.py
  - tests/acceptance/test_at_20.py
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
  - docs/spec/issues/e04-acceptance-coverage-*.md
lane: integration
gate: python3 scripts/dev.py test tests/acceptance/test_at_06.py tests/acceptance/test_at_07.py tests/acceptance/test_at_08.py tests/acceptance/test_at_09.py tests/acceptance/test_at_20.py && python3 scripts/trace.py require AT-06 AT-07 AT-08 AT-09 AT-20 && python3 scripts/dev.py check
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/acceptance.json --step e04-acceptance-coverage && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T23:00:18Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Acceptance tests of coverage, HPML and re-evaluation

The acceptance tests of specification section 11 prove the product end to end: load a scenario, do the `When` through the services, assert the `Then`. On the first attempt a script copies the batch drafts into place. If the gate passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the test files in your worktree can be drafts. Do not trust them. Notes from the drafter are in `plans/los-poc/drafts/acceptance/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11, tests AT-06, AT-07, AT-08, AT-09, AT-20, and each rule, deadline and gate that they name.
- The scenario folders in `data/seed/` and their `README.md` files.
- `src/los/services/` and `tests/conftest.py` (the fixture `seeded_rt`).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- One file for each test: `tests/acceptance/test_at_06.py`, `tests/acceptance/test_at_07.py`, `tests/acceptance/test_at_08.py`, `tests/acceptance/test_at_09.py`, `tests/acceptance/test_at_20.py`. Each file has `pytestmark = pytest.mark.spec("AT-nn")` with its own ID, a docstring that quotes the Given, When and Then of the specification, and one test function for each case of the Then (the `At ...:` variants are separate functions or parameters).
- Use the fixture `seeded_rt` and the scenario IDs. Do the `When` through service functions (`los.services`, and the process functions that are one user action: `record_decision`, `consummate`, `release_disbursement`, `book`). Do not write to the fact table or the event table directly, except to set the clock. A helper that several files need goes in `tests/acceptance/conftest.py` (keep what is there).
- Assert the exact dates, amounts and outcomes of the specification. A date is a `datetime.date`, an amount is a `Decimal`.
- AT-06: assert that no deadline row DL-01 to DL-07b exists, that AR-09 is `required`, and that gate G-05 has a blocker for DL-24 until N-04 is sent.
- AT-08 and AT-09: change the derived APR (8.049) and the contract price (220000.00) through the services for the second case.
- AT-20: start from an agricultural request with EV-03 already on the log (six elements received before the change), edit the purpose allocation so that the consumer class is primary, and assert: EV-19 on the log; AR-03 `covered`; AR-04, AR-05 and AR-09 re-evaluated; tasks raised; DL-01 computed from the original EV-03 time and `missed` or at risk at the test date.
- If a test of this step fails because the code is wrong, repair the code in the smallest way, and add a unit test for the fault beside the tests of that module. If it fails because the specification is wrong, silent or unclear, do not bend the code: write an issue file and build the more restrictive reading. Never change a test of the specification's own numbers to make it pass.

## Do not change

- The specification.
- The numbers of the acceptance tests.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- e01 and e02: the scenarios.
- e00-wave-acceptance: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AT-06 AT-07 AT-08 AT-09 AT-20` passes.
- Each `Then` of each test is asserted, including the second case where the specification gives one.
- The gate passes.

## Record

Gate: the command in the front matter. Result: pass (1650 tests, trace ok) on 2026-12-04.

- AT-07, AT-08, AT-09, AT-20: the batch draft passed as it was.
- AT-06: the draft was repaired by the code fix below (no change to its assertions).
- Code fault repaired: `src/los/services/pricing.py` `_derive_eir` counted stock in the EIR but never derived `stock_purchase.included_in_eir`. N-04 could not be built (FactError). It now derives `included_in_eir = True` for each stock row with an amount. Unit test: `tests/services/test_pricing.py::test_exempt_loan_stores_eir_and_no_apr`.

## Resume notes

(none)
