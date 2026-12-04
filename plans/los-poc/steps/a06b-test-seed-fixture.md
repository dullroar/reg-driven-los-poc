---
id: a06b-test-seed-fixture
status: done
depends_on: [a06a-loader-expected]
touches:
  - tests/fixtures/seed/**
  - tests/conftest.py
  - tests/api/conftest.py
  - tests/web/conftest.py
  - tests/db/test_loader.py
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_context.py
claimed_by: ""
claimed_at: ""
evidence: "python3 scripts/dev.py check && python3 scripts/check_context.py: 1592 passed, context checks ok, 2026-12-04. For later steps: tests of code use tests/fixtures/seed/; only the scenario tests in tests/seed/ load data/seed/."
---

# The tests of the earlier steps use a fixed copy of the seed, not `data/seed`

The orchestrator added this step on 2026-12-04. Steps `e01-seed-consumer` and `e02-seed-agricultural` stopped as blocked. They add scenarios to `data/seed/` and make `s01-rural-home` richer, as their step files tell them. But tests of earlier steps load all of `data/seed/` and assume that it holds only `00-institution` and the first `s01-rural-home`. Examples: one party row after `los load`; no decision rows; no pricing and no valuation on `s01`; notice N-03 applies to `s01`. Those tests fail for a cause that is not in the seed steps.

`data/seed/` is demonstration data. Later steps change it. The tests of the code need data that does not change. This step gives them a fixed copy.

## Change

- `tests/fixtures/seed/` (new): an exact copy of `data/seed/` as it is at the start of this step (`00-institution/` and `s01-rural-home/`, every file, the same bytes). Use `cp -r`. Do not change the copy.
- `tests/conftest.py`, `tests/api/conftest.py`, `tests/web/conftest.py`: `SEED_DIR` points to `tests/fixtures/seed`. Change the docstring that names `data/seed/`. Change nothing else.
- `tests/db/test_loader.py`:
  - `SEED` points to `tests/fixtures/seed`.
  - `test_command_reset_and_refusal`: pass `--seed` with the fixture folder to each `main(["load", ...])` call that counts rows, so the counts stay true.
  - Add `test_command_loads_the_demonstration_seed`: `main(["load", "--db", <tmp db>])` with the default seed folder returns `0`. Do not assert counts of rows in it. This test proves that `data/seed/` loads while later steps change it.
- Do not change any other test file. If another test outside `tests/seed/` reads `data/seed/` directly, write its name in "Resume notes" and stop as blocked.

## Do not change

- `data/seed/`, `src/`. Files outside `touches`. The `gate` command.

## Done when

- The gate passes. `grep -rn '"data" / "seed"' tests --include=*.py` finds only `tests/seed/` and nothing in the four files above.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date. Write one line for later steps: tests of code use `tests/fixtures/seed/`; only the scenario tests in `tests/seed/` load `data/seed/`.

## Resume notes

(none)
