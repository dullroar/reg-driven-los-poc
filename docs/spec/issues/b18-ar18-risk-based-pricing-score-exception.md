---
id: b18-ar18-risk-based-pricing-score-exception
spec_ids: ["AR-18", "076", "174", "175"]
kind: unclear
status: open
---
## What the specification says

Rule AR-18 says that a lender gives a risk-based pricing notice when it uses a consumer report to set terms that are materially less favorable. The credit score disclosure exception of 12 CFR 1022.74(d) is marked **[U]**. The specification does not say if the institution uses it.

## The problem

The exception applies to credit secured by residential real property with 1 to 4 units. The lender then gives the credit score disclosure and not the risk-based pricing notice. The specification does not say how the lender chooses between the two.

## What this step did (the working assumption, the more restrictive reading)

The rule gives the outcome `score_disclosure_exception` whenever the exception is available. Most mortgage lenders do this. The rule uses the exception only when the facts prove it: the collateral type can be residential real property, the unit count is 1 to 4, and `attached_to_real_property` is `Y`. A missing or `Unknown` fact gives `indeterminate`.

## What the institution must decide

Does the institution use the exception? If not, the outcome for residential real property credit must follow the terms test.
