---
id: systest-s02-flood-coverage
spec_ids: [AR-16, DL-28, G-05, G-06, AT-15, "160", "161"]
kind: gap
status: deferred
---
## What the specification says

AR-16 item 4 says that `required_coverage` is at least the lesser of the outstanding principal balance and the maximum NFIP limit. DL-28 says that flood insurance is in force before the loan is made and for the term. G-05 needs DL-26 to DL-29 met. G-06 needs flood insurance in force. AT-15 says that coverage is at least the lesser of the loan amount and the NFIP maximum, and that G-05 is blocked until the policy is on file.

## The problem

- The specification does not say that DL-28, G-05 or G-06 compares the amount of the policy with `required_coverage`. DL-28 is a plain event. A user can record it with a policy that is too small on file.
- It does not say how to add the amounts of more than one policy.
- It does not say how to share one policy between two loans or two collateral links on one collateral.
- It does not say on which day a policy must be in force for G-05.

## What this step did (the working assumption)

- G-05 and G-06 compare the amounts. DL-28 stays a plain event.
- For each collateral link whose AR-16 result is `designated_loan`, the system adds the `building_coverage` of the flood policies on the collateral that are in force. It compares the sum with the `required_coverage` of the current AR-16 determination. A short sum gives the blocker `G05_FLOOD_COVERAGE_SHORT` or `G06_FLOOD_COVERAGE_SHORT`.
- G-05 uses the consummation date. G-06 uses the date of the release.
- A policy counts only when it has an effective date and an expiry date, and the day is between them. A policy with no building coverage counts as zero.
- A designated loan with no required amount blocks. An approved override of AR-16 can give this case.

At that stage these points stayed open:

- Each link is compared alone. Two links on one collateral can rely on the same policy amount.
- The system adds all policy records. A policy that a user enters two times counts two times.
- The system does not check the acceptance of a private policy (`private_policy_basis`, requirement 162).
- G-06 compares with the amount of AR-16, which uses the loan amount and not the outstanding principal balance.

## Proposed change

State in section 7.3 that G-05 and G-06 need flood building coverage of at least `required_coverage`. State the day on which the policy must be in force. State how to treat more than one policy, a replaced policy and more than one loan on one collateral.

## Resolution

Deferred. The owner decides. The code now blocks G-05 and G-06 when the flood building coverage in force is less than the required coverage, as the working assumption above says. The record of DL-28 does not compare the amounts.

Revision 4 and `s09-flood` supersede the per-link implementation above. G-05 and G-06 check the credit request's minimum and the active policy evidence for each required building. They credit no more than the building's applicable NFIP and insurable-value cap. No fixed share of the total is assumed. A multi-building policy needs supported allocations, while a single-building policy can still use its ordinary building coverage amount when the scope is unambiguous. An event under DL-28 does not provide this amount or building evidence.

The code distinguishes a recorded outstanding principal balance from an origination estimate based on the note, commitment, approval, or request. It holds a known other live credit exposure on the same identified building for review. It does not monitor repayments and advances throughout servicing or validate private-policy acceptance. Policy replacement and combined balances or interests across distinct loans still need institution and counsel review. See [12 CFR 614.4930](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S/section-614.4930) and [the Interagency Flood Insurance Q&A, Amount Q5–Q7 and Other Security Interests Q3–Q4](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm).
