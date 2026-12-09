---
id: c20-spec-revision-1-preprinted-waiver-code
spec_ids: ["DL-R3", "3.10", "4"]
kind: improvement
status: applied
---
## What the specification says

Section 4 now lists the value `preprinted_waiver_form` for `document.document_type`. DL-R3 forbids a waiver on a pre-printed form.

## The problem

The code set in `data/reference/code_sets.csv` has no such value. Only a caller that writes the fact directly can set it, so the waiver check cannot see it.

## What this step did

The specification names the value. This step may not change data.

## Proposed change

Add `preprinted_waiver_form` to `document.document_type` in the reference data.

## Resolution

Applied. The data exists now. `data/reference/code_sets.csv` has the value `preprinted_waiver_form` ("Pre-printed waiver form") in the code set `document.document_type`. A user can select it when the user records a document. The waiver check in `src/los/deadlines/conditions.py` reads it. `tests/test_catalog.py` and `tests/deadlines/test_conditions.py` prove the two parts. The specification needed no change, because section 4 names the value already.

Raised by the issue `c06-deadlines-conditions-readings`.
