---
id: t10-hmda-cost-evidence-limits
spec_ids: [119]
kind: gap
status: deferred
---

## What the specification says

The HMDA register reports the applicable disclosure amounts and loan terms for each covered transaction.

## The problem

A historical summary does not establish a complete delivered Closing Disclosure. An absent local disclosure leaves the costs for review unless a documented coverage decision makes them inapplicable. An approved but not accepted rate needs a term version tied to the approval decision. A non-TRID originated rate uses a separately documented coverage result and executed term. An unknown prepayment penalty term needs review.

The supported structured purchase disclosure records the ATR scope, borrower-paid loan costs and origination charges, discount points, general lender credits, interest rate, and penalty term. Other loan types need a structured disclosure and source evidence for their applicable amounts. A valid partial exemption needs separate institution evidence.

## What this step did

The register uses a verified original communication for the request and reporting cutoff. It retains the communication and send-event evidence in quarter lineage. The annual export returns the source and cutoff selected for each disclosed cost row. A locked quarter stays unchanged. The annual export selects the disclosure issued by the annual cutoff.

## Proposed change

Add the missing applicability and term evidence for other transactions. Add structured disclosure content for the other loan types before reporting their cost values.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
