# h05a: a catalog test counts the entities

## Problem

The step adds three entities in `data/reference/entities.d/h05a-decision-services.csv`. This is what the step asks for.
The test `tests/test_catalog.py::test_real_catalog_loads` checks `len(catalog.entities()) == 27`. It now finds 30.
The gate command `python3 scripts/dev.py check` runs this test, so the gate fails.
The file `tests/test_catalog.py` is not in `touches` of the step.

All other work of the step is done. The three test files pass, and 1537 other tests pass.

## Need

Change the number 27 to 30 in `tests/test_catalog.py` line 30. Either add the file to `touches` of the step, or
make the test count the rows of `entities.csv` only, so that a step that adds `entities.d/` rows does not break it.

## Choice made

The test is not changed. The step stops as blocked. A change to the test outside `touches` fails the step.
