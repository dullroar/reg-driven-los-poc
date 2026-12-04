# h02-api-facts: the error `invalid_fact` has no field names for a bad cell

## Problem

The step file says that a bad cell of `facts.record` is 422 `invalid_fact` with the attribute in `fields`.
`outcome_for_error` in `src/los/operations/registry.py` makes `fields` an empty object for each `FactError`.
Step `h02-api-facts` may not change the registry.

## Reading that was built

- The status and the `error.code` are as the step file says. Nothing is written.
- The `error.message` starts with `entity.attribute:` for the bad cell. A client can read the attribute there.
- `error.fields` is empty.

## Proposed change

A later step that owns `registry.py` should let `FactError` carry a `fields` value, and fill `error.fields`
with `{"entity.attribute": message}`. Then `facts.record` can pass the field name with no other change.
