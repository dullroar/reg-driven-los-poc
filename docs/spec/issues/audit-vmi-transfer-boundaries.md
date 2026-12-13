---
id: audit-vmi-transfer-boundaries
spec_ids: ["121", "122", "123", "124", "125", "126", "127", AR-07, AR-08, MI-1, MI-2]
kind: gap
status: deferred
---

## What the specification says

[Regulation B section 1002.13 and its official interpretations](https://www.consumerfinance.gov/rules-policy/regulations/1002/13/) describe requests, voluntary answers, applicant and co-applicant treatment, and observation. [Section 1002.4(c)](https://www.consumerfinance.gov/rules-policy/regulations/1002/4/) requires written applications for covered credit. [Section 1002.5](https://www.consumerfinance.gov/rules-policy/regulations/1002/5/) separately governs permitted inquiries. [Regulation C Appendix B](https://www.consumerfinance.gov/rules-policy/regulations/1003/b/) distinguishes video, nonvideo and an absent co-applicant and limits observed categories.

## The problem

AR-07 determines loan-level coverage but does not decide whether a lender requested each item, documented its written application, gave the notice, qualified for a same-creditor refinance or unaffiliated shopping service exception, or recorded a missed request. It does not validate all construction, permanent-financing and home-equity exceptions in the official interpretation. A monitoring write or refusal cannot prove whether an earlier prohibited question was asked. The field guard does not evaluate a separate permitted marital inquiry under community-property law. Unknown community-property facts are not a violation finding. The current institution does not evaluate the self-test disclosures or special-purpose, court-order and other permissions in section 1002.5. See [the ECOA issue](s06-ecoa-transfer-boundaries.md).

The institution still needs a documented policy for the source plan's shared more restrictive marital terms reading, including individual unsecured credit in a community-property state. No VMI or ECOA rule here claims it has checked the form. The source plan distinguishes a prohibited information request, collection deficiency and policy exception. The LOS access log records operational writes, refusals and reads; it is not an examiner finding or an evaluation of policy exceptions.

A current stored role does not prove who was first on the original collection form. The register already leaves ambiguous applicant ordering unresolved. The staff-observed context is a scoped assertion, not independent proof of presence or of what an applicant saw or supplied. In particular, an online context without a video distinction remains unknown. Partial mixed applicant-supplied and observed subcategories cannot always be reconstructed from a single item-level observation flag. Old locked snapshots keep their original evidence; old ineligible historical monitoring rows are not deleted.

## What this step did

The shared store permits the monitoring write only for an individual applicant, co-applicant, borrower or co-borrower when the request-level rule establishes monitoring scope. Known excluded recipients are refused and logged; unknown role or party kind is held for review. HMDA-only scope does not authorize a Regulation B marital-status monitoring answer or decline. Age and marital status cannot be recorded as visual observations. This is a control on the supported monitoring route, not a determination that another inquiry was unlawful.

The restricted per-person collection context captures staff-observed channel and presence. The HMDA FIG uses it only where it can distinguish the channel or the first co-applicant's absence. It leaves contradictory observations and observed subcategories requiring self-identification for review. Independently supplied answers remain reportable. Snapshot fact IDs and locked quarter history remain separate from later changes; non-compliance users do not receive the values.

## Proposed change

Specify scoped evidence and review for written applications, source-form requests and notices, the official exceptions, permitted separate inquiries and their disclosures. Define the actual first co-applicant ordering and mixed-source category evidence. Agree the institutional marital wording with counsel before implementing a shared ECOA/VMI result. Validate and retain application materials without treating a restriction log as an independent violation decision.

## Resolution

Deferred for the institution and counsel. Missing facts and unsupported permissions remain review. Do not infer an inquiry, violation, collection deficiency or policy exception from an absent monitoring row.
