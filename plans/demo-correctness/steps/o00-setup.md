---
id: o00-setup
status: pending
depends_on: []
touches:
  - pyproject.toml
  - uv.lock
  - scripts/dev.py
  - tests/tools
  - README.md
lane: none
gate: python3 scripts/dev.py run -- python -c 'import xdist' && python3 scripts/dev.py check
agent: operator
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Add a parallel test runner (operator)

## Why

The gate of each step runs all tests. On 2026-12-09 `python3 scripts/dev.py check` took 16 minutes 53 seconds on one process (3172 tests). The same tests passed in 3 minutes 57 seconds on 10 processes with `pytest-xdist`. A new dependency is an operator action, so a loop agent cannot do this step.

## Read first

- `AGENTS.md`, the section "Tools": a new dependency is an operator action.
- `scripts/dev.py` and `pyproject.toml`.

## Change

- Add `pytest-xdist` to the development dependencies in `pyproject.toml`. Make `uv.lock` again.
- Make `python3 scripts/dev.py check` run the tests on several processes. Read the number from the environment variable `LOS_TEST_PROCESSES`. The default is `auto`. The value `1` gives one process.
- `python3 scripts/dev.py test` stays as it is: the caller can give `-n`.
- Say the change in the usage text of `scripts/dev.py`. Run `python3 scripts/build_indexes.py` if the "Run me when" line changes.
- Run the check two times. If a test fails only on several processes, repair the test so that it does not share a file or a port, or mark it to run alone. Do not remove it.
- Merge the change into the branch `plan/demo-correctness` under the merge lock of the driver, as in plan `role-pilot` step `a01-setup`.

## Done when

- `python3 scripts/dev.py check` passes two times in a row on several processes.
- The record gives the time of the check before and after.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
