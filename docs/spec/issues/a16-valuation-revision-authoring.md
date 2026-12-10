---
id: a16-valuation-revision-authoring
spec_ids: ["016", "054", "EV-08", "DL-14a", "IC-2"]
kind: gap
status: deferred
---
## What the specification says

A late Reg B waiver is limited to an actual clerical-only revision, with timely prior delivery to an eligible applicant and receipt of the revision by closing. The revision must not change the estimate, calculation or method. Appraisal completion must retain the assigned evaluator, independence and credential controls. [Regulation B § 1002.14(a)(1) and comment 6](https://www.consumerfinance.gov/rules-policy/regulations/1002/14/#14-a-1).

## The problem

The product can record delivery against two exact EV-08 valuation versions and assess the narrow exception. A second real HTTP completion of the same valuation with a later time is refused because changing `valuation.completed_at` needs a reason. `valuations.complete` does not accept a revision or a change reason. Sending the same unchanged completion twice does not establish different actual appraisals and cannot be used to construct the missing evidence.

## What this step did

The checkpoint separates the live HTTP availability check from the legal-timing fixtures. It does not extend valuation completion to accept an unaudited revision.

## Proposed change

Define how the assigned evaluator records a truly revised appraisal, its document, the recorded and effective times, the prior version and the revision basis. Keep the previously completed version and any decision or copy that relied on it. A clerical assertion cannot clear a changed estimate, calculation or method. Agree on where a material revision requires new evaluation or underwriting evidence before implementing the API.

## Resolution

Deferred. Cycle 4 uses live HTTP to check the ordinary waiver boundary and the independent HPML copy obligation. The controlled valuation-copy tests supply actual distinct event versions and verify the clerical evidence requirements separately. This does not prove that the current API can author and deliver a later revised appraisal from start to finish. No permission or evidence check is relaxed.
