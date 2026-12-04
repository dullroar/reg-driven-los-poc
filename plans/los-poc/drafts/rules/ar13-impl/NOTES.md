No extension CSV files are needed. Every fact and parameter that the rule reads is already in the catalog.

Assumptions. Each one takes the more restrictive reading, or follows the step file where the specification is silent.

1. Real estate list.
   - These collateral types are real estate: farm_real_estate, dwelling_1_4, multifamily, commercial_real_estate, unimproved_land.
   - A manufactured_home is real estate only when attached_to_real_property = Y. N gives not_real_estate. Unknown or absent gives indeterminate.
   - "other" is treated as not real estate. A cooperative unit (collateral.cooperative_unit) is not checked, because co-op shares are not real property under 614.4260. The specification should say if "other" or co-op collateral can be real estate.

2. Order of checks for dwellings.
   - For a dwelling_1_4 or a manufactured_home, an indeterminate AR-05 gives indeterminate. The rule checks this before the real-estate test.
   - So an unattached manufactured home with an undecided AR-05 is indeterminate. The HPML manufactured-home alternatives can still apply to it.
   - The missing fact is named "determination:AR-05:<credit_request_id>", as AR-03 does for AR-01.

3. When the repayment source is read.
   - The rank 1 repayment source is read only when the value is over the licensed threshold. Only that case needs it, both for 614.4265(c) and for exemption (a).
   - The facts are read without a default, so Unknown or absent gives indeterminate. depends_on_real_estate_rental is read only when depends_on_collateral_sale is N.
   - When no repayment_source has rank 1, MissingFact names "credit_request:<id>:child:repayment_source:rank_1". This follows the "parent:" form in base.py.

4. Undecided AR-01. When AR-01 is indeterminate, the rule gives no business-loan exemption and does not return indeterminate. Requiring an appraisal is the more restrictive result.

5. Exemption claims.
   - A claim of business_loan_not_real_estate_dependent is accepted only when test (a) passes.
   - The flag taken_in_abundance_of_caution without a claim gives no exemption.
   - Claims of lien_not_required_other_reasons, subsequent_transaction and us_agency_guaranteed are accepted as claimed. No fact describes them: for example, the "conforming appraisal" condition of a US-agency guarantee is not checked.

6. Exemptions apply only when the value-based result is an appraisal. A value at or below the licensed threshold gives valuation with an empty exemption_basis.

7. HPML and exemptions together.
   - When AR-05 raises an exempt result back to appraisal_licensed_or_certified, exemption_basis keeps the FCA basis.
   - income_capacity_documentation_required is computed even when an exemption under (b) applies. Whether 614.4265(c) applies to exempt transactions is not stated.

8. AR-05 details. The rule reads appraisal_required, principal_dwelling_collateral_id and second_appraisal_required. It compares the booleans with "is True", so the AR-05 step must store real bools under those keys.

9. Details by outcome.
   - Not-real-estate results carry transaction_value "" because the value is not read.
   - Indeterminate results carry empty details, the same as results from evaluate().

10. Cites. All four paragraphs are given for real-estate outcomes. Only 614.4260(b) is given for not_real_estate.
