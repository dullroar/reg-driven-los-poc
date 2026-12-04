No extension CSV files: every fact and parameter that the rule reads is already in attributes.csv, attributes.d/a09-rules-base.csv or parameters/base.csv.

Points for the engineer and for specification issues (docs/spec/issues/b19-ar19-hvcre-*.md):

1. 1-4 family threshold (gap). The 50 percent dwelling share and the 1 to 4 unit range are module constants (DWELLING_SHARE_MINIMUM = Decimal("0.5"), MIN/MAX_RESIDENTIAL_UNITS). The architecture says that a threshold must be a parameter. But the step file fixes the list of parameters, and tests written from that list would not supply a new one, so reading a new parameter would make those tests indeterminate. Proposal: add a regulatory parameter `hvcre_one_to_four_family_dwelling_share_pct` (50, 12 CFR 628.2) in a later step, and read it at that time.

2. Reclassification (requirement 150) is out of scope. It is a servicing event after origination. The module docstring says this. Propose an issue that moves 150 to a servicing scope.

3. Manufactured home. It is counted as land or improved real property for the "secured by real estate" test. This is the more restrictive reading, because a manufactured home can be real property. The rule does not read attached_to_real_property, because the step does not list it.

4. No repayment_source rows. The rule gives indeterminate, with missing fact "credit_request:<id>:repayment_source". It does not treat this case as repayment_not_dependent. The rule reads only the three flags that the step lists. It does not read depends_on_real_estate_rental; rental income is taken to be future income of the property.

5. Repayment flags. A flag that is Unknown or absent gives indeterminate only when no flag of any source is Y.

6. Exclusions use defaults, so a missing fact means that the exclusion is not claimed:
   - An indeterminate AR-01 does not claim the agricultural land exclusion.
   - The agricultural land exclusion also needs at least one allocation, and each allocation must have a known use. The spec also names "§ 613.3000 borrowers" (AR-10). The step uses AR-01 only, and the rule follows the step.
   - The 1-4 family exclusion needs a known use other than develop_land.

7. contributed_capital_pct is a percent: capital * 100 / as_completed_value, as a plain Decimal text. Examples: "12.5" for 500000.00 of 4000000.00, "15" for 600000.00 of 4000000.00, "14.99999975" for 599999.99. It is filled whenever both facts exist, also for the outcome hvcre. risk_weight_pct is str() of the parameter ("150"). It is empty unless the outcome is hvcre.

8. Cites hold 12 CFR 628.2 and 628.32(j) on every result.
