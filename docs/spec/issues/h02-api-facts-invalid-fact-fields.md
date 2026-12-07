---
id: h02-api-facts-invalid-fact-fields
spec_ids: ["F-1", "3", "0.4"]
kind: improvement
status: deferred
---
## What the specification says

The specification does not say how the API reports a bad fact cell. The step file of h02-api-facts says that a bad cell of `facts.record` is 422 `invalid_fact` with the attribute in `fields`.

## The problem

`outcome_for_error` in `src/los/operations/registry.py` makes `fields` an empty object for each `FactError`. The step `h02-api-facts` may not change the registry.

## What this step did

The status and the `error.code` are as the step file says. Nothing is written. The `error.message` starts with `entity.attribute:` for the bad cell, so a client can read the attribute there. `error.fields` is empty.

## Proposed change

A later step that owns `registry.py` should let `FactError` carry a `fields` value and fill `error.fields` with `{"entity.attribute": message}`.

## Resolution

Deferred. This is a defect of the code and not of the specification. The specification does not describe API errors, so it does not change. A later step that owns `registry.py` must make the change.
