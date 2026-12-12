---
id: h05a-decision-services-catalog-test-counts-entities
spec_ids: ["3.11", "CD-1"]
kind: improvement
status: applied
---
## What the specification says

Section 3.11 needs three new entities for the decision services.

## The problem

The test `tests/test_catalog.py::test_real_catalog_loads` checks `len(catalog.entities()) == 27`. With the three new entities it finds 30, so the gate of step h05a fails. The test is not in `touches` of the step.

## What this step did

The test was not changed. The step stopped as blocked.

## Proposed change

Change the number to 30, or make the test count only the rows of `entities.csv`, in a step that lists the test in `touches`.

## Resolution

Closed. The catalog test now asserts 38 entities, including the three process records. The focused catalog test passes.
