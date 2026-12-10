---
id: c10-notices-rest-n07-model-clause-compare
spec_ids: [N-07]
kind: gap
status: deferred
---
## What the specification says

N-07 must follow "substantially the model clause in Subpart S Appendix A" (12 CFR 614.4935(b)).

## The problem

The author of this template did not have the text of the model clause when the template was written. The template follows the model clause in substance only. It says that federal law requires an escrow of the premiums and fees for flood insurance, that the amounts are collected with the loan payments, that they are held in an escrow account and paid when due, and that the duty to keep the insurance in force stays.

## What this step did (the working assumption)

The template `N-07.txt.j2` is the best reading. The data function stops with a `ControlError` when AR-16 does not set `escrow_required`.

## Action needed

A person must compare the template with the model clause of 12 CFR Part 614 Subpart S Appendix A. Change the template where the wording or the content differs.

## Proposed change

None to the specification. The check is a task for a person.

## Resolution

Deferred for a compliance officer or counsel to compare the finished notice with the model clause. The automated comparison on 2026-12-10 used [12 CFR 614.4935(a) and (b) and Subpart S Appendix A](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S). The demo template now says when and for how long the premiums and fees are collected, and who is paid from the escrow account. This applies both when escrow is required and when the lender may require it later. The text does not promise a separate account dedicated to flood insurance. Template version 3 applies to new notices and does not change previously sent texts or the N-06 delivery pairing. The source comparison and automated tests do not complete the deferred human review.
