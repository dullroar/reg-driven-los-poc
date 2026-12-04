Assumptions the tests make about the rule module (all from the step file unless stated):

1. Context shape. The subject is a collateral_link. Its parents are named "collateral" and "credit_request" (architecture section 6). The structures and flood determinations are children of the collateral.

2. Loan amount. The tests put the loan amount in `credit_request.note_amount`. It is the first attribute in the order of architecture section 9, so every correct implementation finds it.

3. AR-02. The AR-02 result is a Result with the outcome text "flags_set" and the flag `residential_improved_real_estate_flood` in details. The real AR-02 outcome texts are not known to this step. The rule must not depend on the outcome text, only on details and on "indeterminate".

4. Exempt results. An exempt result asserts `escrow_required` false in one test (state owned). Reason: when no insurance is required, there is no premium to escrow.

5. Empty values. When escrow is not triggered at all (no AR-02 flag and not a manufactured home), the tests expect an empty `escrow_exception`. "Empty" is accepted as "" or None.

6. NFIP limit key. Residential units 0 gives `non_residential_building`, because the step file uses the residential units to choose the key. The year of the limit is the year of ctx.as_of.

7. Escrow exceptions with lien position. The tests read `lien_position` from collateral_link. They give `senior_lien_flood_coverage_adequate` only when the lien position is over 1.

Points to check against the specification:

- Detached structure exemption. Specification AR-16 step 3 says "a non-residential detached structure that is part of a residential property". The step file drops "part of a residential property" (each structure is detached and not residential). The tests follow the step file. A specification issue may be needed.
- Insurable value cap. OI-05 has the working assumption "do not cap at insurable value". But parameters/base.csv sets `flood_cap_at_insurable_value` true. The tests cover both values.
- Required coverage text. The tests compare it as Decimal(text), so "250000.00" and "250000" both pass.
