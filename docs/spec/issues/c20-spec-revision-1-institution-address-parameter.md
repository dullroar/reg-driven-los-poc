---
id: c20-spec-revision-1-institution-address-parameter
spec_ids: ["1.1", "N-01", "G-04"]
kind: improvement
status: deferred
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

Deferred. The operator or a later data step adds the parameter. The code is correct as it is: it stops when the value is missing. Raised by the issues `c09-notices-core-creditor-address-and-receipt-event`, `c12-gates-decision-reasons-reviewed-by` and `c17-services-review-deadline-events`.
