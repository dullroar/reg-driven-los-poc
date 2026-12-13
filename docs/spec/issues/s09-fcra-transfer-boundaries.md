---
id: s09-fcra-transfer-boundaries
spec_ids: [AR-17, AR-18, DL-30, N-01, N-12, N-13]
kind: unclear
status: deferred
---
## What the specification says

AR-17 identifies adverse-action report and score content. AR-18 identifies a risk-based pricing notice or the institution's selected residential score-disclosure route. DL-30 tracks each affected consumer and request.

## The problem

The institution selected the residential disclosure policy in `b18-ar18-risk-based-pricing-score-exception`. The score-basis record separately proves what route and consumer it serves; qualification alone is not delivery. Section 1022.74(e) also permits a score-disclosure route for other extensions of credit, but this product has no corresponding selector, content, distribution source or delivery proof. Decide whether to offer it before implementing it. See [12 CFR 1022.74(d) to (f)](https://www.consumerfinance.gov/rules-policy/regulations/1022/74/).

The pricing record has a direct materially-less-favorable-terms assertion. It does not model the lender's score proxy cutoff, top tier group, prescreened offer and later report use, or independently prove the basis for that assertion. The product does not apply a prescreened exception from a single flag. Decide how to record and verify each pricing method and its conditions before relying on these unmodeled alternatives. See [12 CFR 1022.72](https://www.consumerfinance.gov/rules-policy/regulations/1022/72/) and [12 CFR 1022.74(c)](https://www.consumerfinance.gov/rules-policy/regulations/1022/74/).

EV-17 records the modeled disbursement and identifies a loan. The product does not model every possible first transaction or use of open-end credit. An event without a resolvable loan is treated conservatively. The current operational hold at consummation remains. Section 1022.74(f) permits delivery no later than the first transaction; a later event with the same timestamp does not establish that it was simultaneous. The implementation does not infer that an ambiguous same-time send met that permission. See [12 CFR 1022.73(c)(1)](https://www.consumerfinance.gov/rules-policy/regulations/1022/73/) and section 1022.74(d)(3), (e)(3) and (f)(4).

The product stores the source report and score but does not prove whether free-text factor descriptions identify the statutory inquiries factor. It preserves the bureau order, prints four factors and includes an inquiries factor as a fifth when its text identifies it. The institution must confirm the factor classification and complete source record. See [15 U.S.C. 1681g(f)](https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title15-section1681g&num=0&edition=prelim).

AR-17 uses reports on application parties; the product does not separately model every third-party or affiliate source and the qualifying conditions in 15 U.S.C. 1681m(b). Staff must review such information and its source before relying on the output. [15 U.S.C. 1681m](https://uscode.house.gov/us/usc/119-134/t15/s1681m/). Business and agricultural purposes follow the LOS AR-01 decision for AR-18; review the purpose and consumer-report uses of an individual in business credit separately for adverse action.

## What this step did

The delivery matcher and notice service check a modeled open-end first draw for the same credit request. Written score disclosures are matched to their actual route, consumer and request. The N-01 adverse-action content uses the same score-factor count rule as the pricing and score notices. These checks do not authenticate the source or establish the other unmodeled routes.

## Proposed change

Decide the non-residential disclosure policy and score-comparison source, model alternative pricing and prescreened evidence, and link external reports and all first transactions to a request. Define structured inquiries-factor identification and third-party or affiliate sources. Confirm the closed-end and unavailable-score operational holds against actual products.

## Resolution

Deferred to the institution and counsel. The existing evidence and notice holds remain in force. No exception is presumed from missing data.
