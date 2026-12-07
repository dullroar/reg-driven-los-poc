No extension CSV files: every fact the rule reads is in attributes.csv (collateral_link.lien_position, collateral.occupancy, purpose_allocation.use_of_proceeds/amount/property_improved_or_acquired). The rule reads no parameter.

Assumptions and possible spec issues (more restrictive reading in each case):
1. AR-02 undecided: the step file says an indeterminate AR-02 result on a first-lien collateral gives indeterminate. The rule also gives indeterminate when the monitoring test needs the AR-02 flag of a collateral that a purchase or refinance row points to. An AR-02 result with no boolean "dwelling_reg_b" in details counts as undecided. missing_facts is "determination:AR-02:<collateral_id>", in the same form as AR-03 uses for AR-01.
2. A missing lien_position on any link gives indeterminate. This holds even when another link already makes copies required.
3. No purpose_allocation rows while collateral is linked: indeterminate, with missing_facts "credit_request:<id>:purpose_allocation". With no collateral link at all, monitoring is false and the rule reads no allocation. The tests must give "only equipment" an allocation row (for example machinery_equipment) or no collateral link.
4. A purchase_dwelling or refinance_debt row with no property_improved_or_acquired gives indeterminate (MissingFact).
5. "Primarily" means strictly more than half, as the step file says. A 50/50 split does not require monitoring. The spec does not say how to treat an exact half (compare AR-01 and OI-07).
6. Only purchase_dwelling and refinance_debt count, as the step file says. purchase_real_estate (a farm that includes a farmhouse, AT-07) and construct_dwelling do not count. The spec may need to say if a farm purchase whose main asset is the home counts under 1002.13(a)(1).
7. Spec 3.5 says collateral.occupancy is "per occupying applicant". The catalog has one value for each collateral, and the rule reads that one value.
8. The rule never reads AR-01. Its outcome is only an engine-order dependency.
