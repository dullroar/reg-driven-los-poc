---
id: h05a-decision-services-no-standards-code
spec_ids: ["3.11", "CD-1"]
kind: gap
status: applied
---
## What the specification says

Section 3.11 has the attribute `underwriting_standard_results[]` (standard, measured value, threshold, met). CD-1 needs an exception record for each unmet standard.

## The problem

The specification names no underwriting standard and no threshold. No code computes them. The operation `underwriting.get` could not return a computed result.

## What this step did

The step stopped as blocked until the operator chose between two options: write the standards as reference data, or return only the exceptions on file.

## Proposed change

Say who sets the standards and the thresholds.

## Resolution

Applied, in section 3.11. The institution sets the standards and the thresholds **[P]**. The proof of concept does not compute them: the caller gives the results to the decision. `underwriting.get` returns the results and exceptions on file.
