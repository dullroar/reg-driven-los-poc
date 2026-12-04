---
id: c13-closing-closing-facts
spec_ids: ["3.13", "G-05", "G-06", "G-07", "015", "145", "161", "201", "202", "203"]
kind: gap
status: applied
---
## What the specification says

G-06 needs "lien position confirmed", "hazard insurance in force" and a test for a nominal advance. G-07 needs the YBS flags on the booked loan. Section 3.13 has no attribute for these. It has no attribute for the time of a release either.

## The problem

The gates read facts that the catalog did not name.

## What this step did

The step added these attributes in `data/reference/attributes.d/c13-closing.csv`: `collateral_link.lien_position_confirmed` (Bool), `insurance_policy.coverage_type` (Text; `hazard` marks a hazard policy, no value is a flood policy), `disbursement.nominal` and `disbursement.released_at`, and `loan.ybs_young`, `loan.ybs_beginning`, `loan.ybs_small` (Bool, copied at booking from the current AR-14 determination). Readings on the restrictive side:

- G-06 needs a hazard policy row for each collateral with a structure, on all loans.
- A disbursement is nominal only when its `nominal` fact is true.
- Joint intent: two or more applicants are the `application_party` rows with the role applicant, co_applicant, borrower or co_borrower. An entity borrower is a party with an `entity_type` other than `sole_proprietorship`.
- Payee change: the user who last set the payee fact may not release the disbursement.
- `consummate` moves an `approved` application to `closing_prep` and then to `consummated`.
- The caller gives `gl_account_map`, `call_report_category` and `cecl_segment`. G-07 needs all three, `risk_weight` and the three YBS flags.

## Proposed change

Add the attributes above to section 3.13 and section 3.12. The operator decides.

## Resolution

Applied. The attributes are in 3.12 (`coverage_type` in `INSURANCE_POLICY`), 3.13 (`nominal`, `released_at`, `ybs_*`) and 3.14 (`lien_position_confirmed`). The other readings stay in the code. The state `closing_prep` and the act that starts it are not in the specification; this stays a known gap for the review steps.
