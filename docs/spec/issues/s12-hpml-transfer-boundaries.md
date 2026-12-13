---
id: s12-hpml-transfer-boundaries
spec_ids: [AR-05, G-03, G-05, DL-15, DL-16, DL-17, "128", "131", "133", "134", "135"]
kind: unclear
status: deferred
---
## What the specification says

AR-05 identifies an HPML and separately decides escrow, first-appraisal and second-appraisal duties. The creditor must use reasonable diligence for prior sales and provide each required appraisal to a consumer in time. See [12 CFR 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/).

## The problem

The lender's review records written prior-sale and agreement document references and the exact facts reviewed. It does not reproduce or authenticate the documents, independently discover conflicting source records, or establish that every available source was reviewed. An unresolved or conflicting result stays pending. Two appraisals can satisfy the regulatory path after reasonable diligence cannot resolve a prior sale, subject to the modified analysis rules. The existing G-05 pending hold does not clear merely because two appraisal records exist: its current check does not establish every required analysis and charge condition. Decide how to document that alternative without weakening the hold.

The additional appraisal analysis must address the difference in prices, market conditions and improvements to the extent required. The current gate checks distinct appraisers, credentials and interior inspection; it does not independently establish all three analyses or the cost allocation. The separate existing appraisal and escrow requirements still apply.

DL-15 uses the institution's documented general business-day calendar. Its modeled trigger remains EV-03. Section 1026.35(c)(5)(ii) instead permits a later determination trigger where the loan was not subject to paragraph (c) at application and becomes subject later. The present receipt-based fallback can impose a conservative early hold or flag, but it does not establish the legally applicable later trigger. An event-bound history is needed before changing that behavior. OI-04 assumes Monday to Friday, excluding recorded office closures and observed holidays; the institution must verify actual days open for substantially all functions.

AR-05 reads the dated national one-unit Freddie Mac baseline, not an arbitrary supplied lower limit. It does not model an applicable high-cost-area or other property limit. For an amount above the national baseline but not above a supported higher applicable limit, a spread from 1.5 to below 2.5 points may be misclassified. Validate the product and county limit before relying on that result. The 2026 and 2027 baseline sources are [FHFA 2026](https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-values-for-2026) and [FHFA 2027](https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-for-2027).

The electronic appraisal copy uses the existing E-SIGN evidence record, scoped to the application, consumer, valuation and completed version. A recorded receipt without current supporting consent and delivery evidence does not establish delivery. Staff must verify the source evidence and the electronic format. The actual or presumed paper receipt is distinct from dispatch. A Regulation B waiver does not waive the HPML timing rule.

A bare `streamlined_refinance` flag does not establish the risk-holder, payment and proceeds criteria of section 1026.35(c)(2)(vii); the appraisal duty remains pending until a supported route exists. A manufactured home is not the mobile-home exemption in section 1026.35(c)(2)(iii). The model does not implement the distinct partial manufactured-home provisions of section 1026.35(c)(2)(viii). The small-credit amount is selected provisionally by expected consummation year and checked again against the actual G-05 date; an unavailable year or threshold remains unresolved. The model does not independently validate each escrow exemption, APOR comparability or every other appraisal exemption criterion. It uses the dated parameter tables and existing institution decisions. Historical application of current section 1026.35 text, including PACE, needs counsel review. An ATR exclusion alone is not proof of a QM appraisal exemption.

## What this step did

The prior-sale operation requires application-linked documents for the sale and agreement, a reviewer, a written-source and conflict attestation, and exact current fact and document versions. G-05 rechecks a saved no-second-appraisal result against current evidence. Generic fact entry cannot create the attestation. A supported positive second-appraisal condition remains required; missing or stale evidence remains pending.

For appraisal copies, the write and read paths require scoped electronic evidence. The HPML copy may be delivered to one identified individual consumer. Regulation B's own recipient rule remains separate. The DL-15 calculation now uses the institution's general business-day calendar.

## Proposed change

Add verified product and area limits, explicit conflict and diligence records, and evidence for the alternative two-appraisal path and its required analyses. Define an event-bound DL-15 determination trigger, verify actual office hours, confirm historical rule versions and document source authenticity.

## Resolution

Deferred to the institution and counsel. The existing offer, closing, escrow and appraisal holds remain in force.
