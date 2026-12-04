---
id: a01-catalog-code-values-missing
spec_ids: ["3.1", "3.4", "3.6", "3.7", "3.8", "3.10", "3.11", "3.12", "024", "042"]
kind: gap
status: applied
---
## What the specification says

Section 3 gives some attributes the type `Code` and gives no values for them. Section 4 has no set for them.

## The problem

A `Code` attribute must be in a code set. These attributes have none:

- `credit_request.product_id` ("from the product catalogue"; no catalogue exists), `credit_request.payment_frequency`.
- `financial_statement.statement_type` (the text names the kinds only in prose), `financial_statement.basis` (given as "cash or accrual" in prose).
- `credit_report.permissible_purpose`.
- `pricing_terms.index_name`, `pricing_terms.adjust_frequency`.
- `fee.fee_type`, `fee.paid_by`.
- `stock_purchase.stock_class`.
- `monitoring_information.sex`.
- `flood_determination.flood_zone`, `flood_determination.escrow_exception_basis`.
- `credit_decision.risk_rating`, `credit_decision.pd_rating`, `credit_decision.lgd_rating`.
- `document.document_type`.
- `insurance_policy.policy_kind` (a new attribute; see the issue `a01-catalog-policy-and-identity`).

## What this step did (the working assumption, the more restrictive reading)

The step chose a short list of plain values for each set. The sets are in `data/reference/code_sets.csv`, named `<entity>.<attribute>`. The lists are working values. The rating sets have the grades 1 to 5 only. The sex set has `female`, `male` and `not_provided`; Regulation C Appendix B needs more detail when HMDA applies.

## Proposed change to the specification

Add each set to section 4 with its values, or say that the institution defines it. For the ratings, give the grade scale of the institution (see the institution decisions).

## Resolution

Applied. Section 4 has a new table of the code sets, with the values of `data/reference/code_sets.csv`. Sets that the institution owns are marked **[P]**. Section 3.11 says that the rating scale is an institution choice and that the proof of concept has the grades 1 to 5. Section 4 says that the `sex` set is not enough when HMDA applies (Regulation C Appendix B). That finer set stays open for the HMDA mapping work (see `c14-reports-hmda-codes`).
