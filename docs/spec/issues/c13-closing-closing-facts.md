# Issue: the catalog lacks some facts that the closing gates read (G-05 to G-07)

Step: c13-closing. Specification: 3.13, 7.3 G-05 to G-07, requirements 015, 145, 161, 201, 202, 203.

## What the specification says

G-06 needs "lien position confirmed", "hazard insurance in force" and a test for a nominal advance. G-07 needs
the YBS flags on the booked loan. Section 3.13 has no attribute for these. It has no attribute for the time of a
release either.

## What the step builds

The step adds these attributes in `data/reference/attributes.d/c13-closing.csv`:

- `collateral_link.lien_position_confirmed` (Bool). G-06 blocks until it is true on each collateral link.
- `insurance_policy.coverage_type` (Text). The value `hazard` marks a hazard policy. A policy with no value is a
  flood policy.
- `disbursement.nominal` (Bool) and `disbursement.released_at` (Timestamp).
- `loan.ybs_young`, `loan.ybs_beginning`, `loan.ybs_small` (Bool). Booking copies them from the current AR-14
  determination.

## Readings that the step settled on the restrictive side

- Hazard insurance: G-06 needs a hazard policy row for each collateral with a structure, on all loans and not only
  on designated loans.
- A disbursement is nominal only when its `nominal` fact is true. An absent fact means not nominal.
- Joint intent: two or more applicants are the `application_party` rows with the role applicant, co_applicant,
  borrower or co_borrower. An entity borrower is a party with an `entity_type` other than `sole_proprietorship`.
- Payee change: the user who last set the payee fact may not release the disbursement. The payee that the
  authorizer enters counts as a change by the authorizer.
- Closing preparation: `consummate` moves an `approved` application to `closing_prep` and then to `consummated`.
  The specification does not name the act that starts closing preparation.
- Booked classification: the caller gives `gl_account_map`, `call_report_category` and `cecl_segment`. G-07 needs
  all three, `risk_weight` and the three YBS flags.

## Proposed change

Add the attributes above to section 3.13 and section 3.12. The operator decides.
