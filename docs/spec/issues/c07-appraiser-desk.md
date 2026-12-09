---
id: c07-appraiser-desk
spec_ids: ["053", "016", AR-13, IC-2]
kind: gap
status: applied
---
## What the specification says

Requirement 053 asks for appraiser qualifications and independence, before the engagement and the acceptance of a valuation. Section 3.5 gives `VALUATION` the attributes `credential`, `independence_attestation` and `no_target_value_certification`. The report certifies that it was not based on a requested value (12 CFR 614.4250(a)(7)).

## The problem

- The specification has no user role for the appraiser.
- It has no rule on what the appraiser may see.
- It does not say which parties cannot be the evaluator.
- It does not say that a valuation is not complete without the two confirmations and the credential.
- It names no citation for the independence of the evaluator.

## What this step did (the working assumption, the more restrictive reading)

- The user role `appraiser` (decision D-1) has a desk. It holds only the orders to the evaluator party of the user.
- The appraiser reads the collateral type, the property address, the legal description, the acres, the dwelling units, the construction method and the order. The appraiser does not read the credit request, the pricing, the decision or a contract price.
- An order is refused when the evaluator owns the collateral. It is also refused when the evaluator has a role other than `evaluator` on an application that holds the collateral. The same check applies at completion.
- The screen offers only a party with the party role `evaluator` on an application. The order operation does not demand that role.
- A valuation of the kind `appraisal` or `valuation`, or with no kind, needs `independence_attestation` true, `no_target_value_certification` true and a credential other than `none`. The three values must be in the completion. A value that was stored before does not count.
- The errors cite 12 CFR 614.4255 for independence, 614.4250(a)(7) for the target value and 614.4260(b) for the credential. The specification does not name 614.4255. A person must verify this citation against the regulation.

## Proposed change to the specification

- Add to section 3.5: the parties that cannot be the evaluator, and the conditions to complete a valuation of the kinds `appraisal` and `valuation`.
- Say what an appraiser may see: the property and the order, and no amount, price or term of the credit.
- Name the citation for the independence of the evaluator after a person verifies it.

## Resolution

Applied in revision 3. Section 3.5, "Evaluator independence and completion". The citation § 614.4255 is marked **[U]**: a person must still check it. Section 7.4 gives the roles.
