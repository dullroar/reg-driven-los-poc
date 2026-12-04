---
id: e07-controls
status: pending
depends_on: [e03-acceptance-trid, e04-acceptance-coverage, e05-acceptance-fca, e06-acceptance-capital-flood-hmda]
touches:
  - tests/controls/*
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
  - docs/spec/issues/e07-controls-*.md
lane: integration
gate: python3 scripts/dev.py test tests/controls && python3 scripts/trace.py require IC-1 IC-2 IC-3 IC-4 IC-5 IC-6 IC-7 && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the tests of the seven internal controls

Specification section 10 gives a test for each control. This step writes each test as the specification words it, end to end, on scenario data.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 10 (the column `Test`).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `tests/controls/test_ic_1.py` to `test_ic_7.py`, each with `pytestmark = pytest.mark.spec("IC-n")` and a docstring that quotes the requirement and its test.
- IC-1: after decisions on several scenarios, the query of decisions without a matching delegation gives zero rows; a decision outside authority can not be recorded. IC-2: try each of the four duty pairs with one user: blocked, or it needs a compensating-control record. IC-3: seed a one-basis-point rate difference between executed and booked terms: booking is blocked. IC-4: pick a register value and a YBS flag: the lineage reaches fact versions with their source and document. IC-5: drop one record of an interface batch: the batch is held. IC-6: the board report reproduces from the records (build it two times; equal). IC-7: change a threshold with two users: an earlier determination keeps its original parameter version, and a new determination uses the new one.
- If a test of this step fails because the code is wrong, repair the code in the smallest way, and add a unit test for the fault beside the tests of that module. If it fails because the specification is wrong, silent or unclear, do not bend the code: write an issue file and build the more restrictive reading. Never change a test of the specification's own numbers to make it pass.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- Each control test fails when the control is removed. Prove one of them by hand (comment the control out, see the test fail, restore it) and say which in the record.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
