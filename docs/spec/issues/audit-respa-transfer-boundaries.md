---
id: audit-respa-transfer-boundaries
spec_ids: ["226", "227", "228", "229", "230", "231", "232", AR-20, DL-35, DL-39, DL-40]
kind: unclear
status: deferred
---

## What the specification says

The initial escrow statement is due for a covered account. [12 U.S.C. 2609(c)(1)](https://uscode.house.gov/us/usc/119-136/t12/s2609/) specifies closing or a 45-day period beginning with establishment. [12 CFR 1024.17(g)](https://www.consumerfinance.gov/rules-policy/regulations/1024/17/) states a settlement-based deadline for a loan-condition account and an establishment-based deadline for a voluntary account established after settlement.

## The problem

The statute does not use the same wording as each regulatory case. The voluntary account established on or before settlement is not expressly described by section 1024.17(g)(1) or (g)(2). A closing much later than the 45-day period raises an interpretation question under the statutory alternatives. The system also cannot verify the contents of an uploaded account statement or its delivery record independently.

The source audit's owner accepted a lender estimate timing alternative and a telephone alternative for affiliated disclosures. The current LOS retains the narrower reviewed policy in [c03](c03-respa-origination-proof.md): it lacks sufficient separately scoped estimate, telephone, and actual disclosure evidence for those alternatives. A failed affiliated-business exemption is not by itself proof of a prohibited payment. The product does not determine whether compensation is a permissible return or an unlawful referral fee from amount alone. Bona fide error and a violation finding require evidence and legal review outside the current draft. Electronic disclosures need separate E-SIGN and recipient evidence; the existing paper delivery route is not proof of an electronic delivery.

Existing escrow calculations use a monthly modeled payment period and review repeating fractions. Nonmonthly payment schedules, voluntary overage agreements and later servicing responsibilities need separate evidence and implementation. Regulatory and institution calendar, primary-purpose and rounding policies must remain distinct. See [c01](c01-respa-evidence-and-scope.md), [c02](c02-respa-coverage-evidence.md), and [t07](t07-escrow-payment-evidence.md).

## What this step did

For a confirmed established optional account, the operational deadline is 45 calendar days after establishment, including when actual settlement is absent. This follows the source owner's statutory interpretation; it does not claim that section 1024.17(g) expressly names the at-settlement voluntary case. A covered determination is needed before the row can be missed. For a loan-condition account the existing actual-settlement clock remains. The system requires separate, scoped statement and delivery records and identifies a missed DL-40 in the RESPA summary. The daily job rechecks dated open RESPA rows and old null-date escrow rows before marking missed. Unknown coverage and timing alternatives retain a review date in the note without an operative due date. Setting the demonstration clock does not itself run the daily job. An invalid legacy open row whose trigger event is missing or unusable cannot be reprojected by the supported writer. The generic job may still mark such an orphan row missed; repair and reconcile that corrupted history before using it as evidence.

## Proposed change

Have the institution and counsel confirm the closing alternative when settlement occurs unusually late, lender-estimate and telephone referrals, electronic form, nonmonthly escrow schedules, retention anchors and evidence needed to substantiate a Section 8 violation or a bona fide error. Keep documentary scope, payment, disclosure and delivery as separate questions.

## Resolution

Deferred. Unsupported alternatives remain in review. The LOS timing is a documented operational interpretation, not a determination of an independent violation or a servicing workflow.
