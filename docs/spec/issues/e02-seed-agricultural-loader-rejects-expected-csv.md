---
id: e02-seed-agricultural-loader-rejects-expected-csv
spec_ids: ["§ 12"]
kind: unclear
status: rejected
---
## Resolution

Rejected (revision 2). This issue is about code, not about the specification. The specification is right and needs no change. The loader now skips `expected.csv` (`EXPECTED_FILE` in `src/los/db/loader.py`), so the fault is fixed.

## What the specification says

The specification names no seed file layout. The plan says the layout below.

## What the plan says

A scenario folder holds one CSV file for each entity, a `README.md` and `expected.csv`.

## The problem

`load_seed` in `src/los/db/loader.py` reads every `*.csv` file of a scenario folder as an entity file. It stops with `expected.csv: 'expected' is not an entity of the catalog`. So no scenario folder can hold `expected.csv`. The step e01-seed-consumer has the same fault.

The fix is small: `load_seed` must skip `expected.csv`, as it already skips `users.csv` for entities. A unit test in `tests/db/test_loader.py` must prove it. The step e02 may not change these files: they are not in its `touches`.

## What this step did

The step wrote the six scenario folders and `tests/seed/test_scenarios_agricultural.py`. It stopped before the gate passes.

## Proposed change

Add a step, or widen `touches` of one step, so that an agent changes `src/los/db/loader.py` and `tests/db/test_loader.py`. Then the step e02 can finish: run the gate and record the outcomes that the rules give.
