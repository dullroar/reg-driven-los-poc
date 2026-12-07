---
id: f01-review-rules-consumer-report-use
spec_ids: [AR-17, AR-18]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). A reading after AR-17 states the target (decision use and pricing use tied to the act) and the current flag reading. The code follow-up is in `g01-spec-revision-2-code-followups.md`.


## What the specification says

AR-17 uses reports that affected the decision and discloses the scores used. AR-18 uses reports that affected pricing for the credit request.

## The problem

Section 3.6 puts `used_in_decision` and `used_in_pricing` on the report of a party. It does not tie the use to a decision or a credit request. It also does not identify the scores that were used if a report has several scores. The rules cannot tell these cases apart with the current facts.

## What this step did

The rules still include reports with the relevant use flag. AR-17 still includes the scores on those reports. The review did not add a narrower filter that could omit required content without a fact to support it.

## Proposed change to the specification

Record decision use against the decision and pricing use against the version of the terms. Identify the report and the scores used for each act. Define how to treat existing records without that evidence.
