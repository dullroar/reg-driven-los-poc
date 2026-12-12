---
id: t04-tolerance-review-boundaries
spec_ids: ["077", "078"]
kind: gap
status: deferred
---
## What the specification says

Tolerance comparisons use unrounded charge amounts, permitted revised baselines, and the final charge at consummation or settlement, whichever is later. A refund and corrected disclosure cure an excess within 60 calendar days after consummation.

## The problem

The prototype's current fee model stores cents and cannot represent the unrounded estimate disclosed for a charge. An amount printed on the summary is evidence of that amount, not proof that settlement is final. A structured settlement evidence record must cover the full charge set, credits and any independently documented previous refund. A recorded finality assertion cannot establish facts not yet available about a later settlement. Later settlement changes need a separately designed update to the locked consummation result and duty; do not treat a preliminary zero as proof that no later excess exists.

## What this step did

The prototype evaluates documented changed-settlement, changed-eligibility and consumer-requested revisions. It also evaluates expiration only with the original estimate, the full documented offer period, and the first qualifying intent event; it evaluates rate-lock points only with an original estimate showing no rate lock, a separately documented lock and rate-dependent origination charges. Current summaries do not disclose the original construction-delay reservation or specific and general lender credits, so construction-delay and rate-dependent credit baseline resets cannot be established from them and need review. A revised Loan Estimate or Closing Disclosure requires charge-specific cause, authorized reason, actual delivery and receipt dates, relevant business calendars, and the threshold for the ten-percent group. An arbitrary latest disclosure or a staff assertion that a revision is valid is not sufficient. The 5 percent plus 6 percent cumulative case uses the information date at which the threshold is crossed. Histories without corresponding request-scoped causal evidence and authenticated disclosures are held for review.

The 10 percent calculation can produce a fractional-cent excess. The rule text does not specify a payable-cent rounding policy. A fractional-cent remaining cure is held for review rather than rounded or passed to the cents-only refund API.

## Proposed change

Capture the original construction reservation and lender-credit fields on future disclosures, and implement later settlement adjustments; decide and document any payable-cent policy before calculating a fractional-cent cure. Preserve the original locked consummation evidence and the provenance of each adjustment.

The construction calculation accepts authenticated `original_on`, `expected_settlement_on`, `initial_construction`, `original_reservation`, and `permit_issued_on` evidence. The revision service binds those facts to the actual original communication and a separate construction/permit record; the current summary does not print them, and the prototype does not create or infer a reservation retrospectively. The credit revision service accepts original and revised request-scoped communication IDs and their disclosed `specific` and `general` credit amounts, plus documented lock and cause evidence. T08/T09 would need to capture the two credit fields on each actual disclosure before the product can apply a credit baseline reset. Current nonzero estimated credits without matching original disclosure fields remain under review.

A fully documented prior refund that reduces the remaining amount to zero is held for review until corrected-disclosure evidence is established. It does not suppress the duty or create a new monetary amount.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
