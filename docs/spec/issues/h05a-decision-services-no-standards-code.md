# Issue: no code computes the underwriting standards

Step: h05a-decision-services. Specification: 3.11, CD-1.

## What the step needs

`underwriting.get` must return the result of each underwriting standard. The step says to compute the standards
with the same code that `record_decision` uses, and not to copy thresholds.

## What is there

- `record_decision` (`src/los/workflow/decision.py`) does not compute standards. The caller gives `standards`
  (`standard`, `measured`, `threshold`, `met`). `_check_standards` only checks the `met` flags.
- No module in `src/los/` holds a standard name or a threshold. `data/reference/parameters/` has none.
- The step forbids a change to `src/los/workflow/`.

So the code to call does not exist. To write it would be to invent the standards and their thresholds. That is a
decision for the operator and the institution.

## Options for the operator

1. Name the standards and the thresholds (a reference table and a function in a step that lists it in `touches`).
   Then `underwriting.get` calls that function.
2. Make `underwriting.get` return only the exceptions on file, and let the caller give the standard results to
   `decide`, as it does now.

The step stops as blocked until the operator chooses. The other four functions do not depend on this choice.
