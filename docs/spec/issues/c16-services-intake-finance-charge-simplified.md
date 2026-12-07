---
id: c16-services-intake-finance-charge-simplified
spec_ids: [049, 050, 093]
kind: improvement
status: applied
---
## What the specification says

Requirement 049 and the attributes `fee.finance_charge` and `fee.origination_charge_for_eir` say that the system derives these two Bool facts from the finance charge rules of Regulation Z and from 12 CFR 617.7115. The specification does not give a table of fee types.

## The problem

The finance charge rules of 12 CFR 1026.4 have many cases: a charge that all applicants pay, a third-party charge that the creditor requires, a bona fide fee, a charge in a real estate transaction, and others. The specification does not say which cases the product must cover.

## What this step did

The module `los.services.pricing` uses a small table (`FEE_FLAGS`), keyed by who gets the fee:

- Paid to the creditor: `finance_charge` and `origination_charge_for_eir` are both true.
- Paid to an affiliate: `finance_charge` is true. `origination_charge_for_eir` is false.
- Paid to a third party: both are false (an appraisal, a credit report, a title or a recording fee).
- A fee that the seller or the lender pays: `finance_charge` is false.

The table does not read `fee_type`. A creditor fee that is not a finance charge (for example, a fee for a service that the creditor charges to all applicants) is shown as a finance charge. This is the more restrictive reading for the APR: it raises the APR.

## Proposed change to the specification

Add a table of fee types to section 3.7. For each fee type and payee category, give the value of `finance_charge` and of `origination_charge_for_eir`, with the citation. Say who may override a derived flag.

## Resolution

Applied in part. Section 3.7 has the table of the working derivation (by payee category), marked **[U]**, and says that the compliance role may override a derived flag by an approved override. The table is not keyed by `fee_type` and does not cover the cases of § 1026.4 one by one. Counsel must add those cases before real use.
