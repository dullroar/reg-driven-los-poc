---
id: c20-spec-revision-1-institution-address-parameter
spec_ids: ["1.1", "N-01", "G-04"]
kind: improvement
status: applied
---
## What the specification says

Section 1.1 now lists the parameter `institution_address`. N-01 prints it.

## The problem

No file in `data/reference/parameters/` has this parameter. The notice function stops with a `ControlError` until an operator sets it. Tests add the value by hand.

## What this step did

The specification names the parameter. This step may not change data, so it did not add the value.

## Proposed change

Add `institution_address` to `data/reference/parameters/` with an invented address for the fictional institution. Let G-04 check it, like `ecoa_agency_name_address`.

## Resolution

Applied. The data exists now. `data/reference/parameters/systest-s03-notice-address.csv` gives `institution_address` an invented address of the fictional institution, effective from 2025-01-01. N-01 reads it through `src/los/notices/render.py`. The test `test_the_reference_data_has_the_institution_address` in `tests/test_params.py` proves the value. The specification needed no change, because section 1.1 names the parameter already.

One part of the proposed change is not built: G-04 does not check this parameter. The notice function still stops with a `ControlError` when the value is missing, so no notice goes out without the address.

Raised by the issues `c09-notices-core-creditor-address-and-receipt-event`, `c12-gates-decision-reasons-reviewed-by` and `c17-services-review-deadline-events`.
