---
id: t10-hmda-cost-evidence-limits
spec_ids: [119]
kind: gap
status: open
---

## What the specification says

The HMDA register reports the applicable disclosure amounts and loan terms for each covered transaction.

## The problem

A historical summary does not establish a complete delivered Closing Disclosure. An absent local disclosure does not prove that no applicable disclosure exists outside the system. The register keeps these cases for review. It also keeps an approved but not accepted rate for review when the applicable approved rate version is not established. The source for a non-TRID originated rate needs a separate applicability decision. An unknown prepayment penalty term also needs review.

The supported structured purchase disclosure records the ATR scope, borrower-paid loan costs and origination charges, discount points, general lender credits, interest rate, and penalty term. Other loan types need a structured disclosure and source evidence for their applicable amounts. A valid partial exemption needs separate institution evidence.

## What this step did

The register uses a verified original communication for the request and reporting cutoff. It retains the communication and send-event evidence in quarter lineage. The annual export returns the source and cutoff selected for each disclosed cost row. A locked quarter stays unchanged. The annual export selects the disclosure issued by the annual cutoff.

## Proposed change

Add documented applicability and versioned approved-term evidence for other transactions. Add structured disclosure content for the other loan types before reporting their cost values.
