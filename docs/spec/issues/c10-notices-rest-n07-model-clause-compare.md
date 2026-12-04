---
id: c10-notices-rest-n07-model-clause-compare
spec_ids: [N-07]
kind: gap
status: open
---
## What the specification says

N-07 must follow "substantially the model clause in Subpart S Appendix A" (12 CFR 614.4935(b)).

## The problem

The author of this template did not have the text of the model clause when the template was written. The template follows the model clause in substance only. It says that federal law requires an escrow of the premiums and fees for flood insurance, that the amounts are collected with the loan payments, that they are held in an escrow account and paid when due, and that the duty to keep the insurance in force stays.

## What this step did (the working assumption)

The template `N-07.txt.j2` is the best reading. The data function stops with a `ControlError` when AR-16 does not set `escrow_required`.

## Action needed

A person must compare the template with the model clause of 12 CFR Part 614 Subpart S Appendix A. Change the template where the wording or the content differs.
