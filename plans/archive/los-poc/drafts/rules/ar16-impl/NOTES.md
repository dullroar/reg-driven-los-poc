1. No extension CSV files: every fact and parameter that the rule reads is in attributes.csv, attributes.d/a09-rules-base.csv, parameters/base.csv or annual_tables.csv.

2. Escrow term exception: no parameter exists for "term of 12 months or less" (614.4935). The rule reuses flood_small_loan_term_months (12). That parameter belongs to the small-loan exemption of 614.4932(b). A separate parameter would be cleaner, but the step file names only this one, and the tests supply only this one. Proposed issue: add flood_escrow_short_term_months.

3. Parameter conflict: flood_cap_at_insurable_value is true in parameters/base.csv (decision OI-05). The working assumption of the specification for OI-05 is "do not cap". The rule follows the parameter. When no structure row exists, the rule does not cap, because no insurable value is known. This gives more coverage, which is the more restrictive reading.

4. Detached-structure exemption: the step file applies it when each structure is detached and not residential. The statute requires a structure that is "part of a residential property". A farm with only a machine shed may not be residential property. The rule follows the step file (test 7). Compliance should confirm this.

5. AR-01 or AR-02 undecided in the escrow branch:
   - The rule first tries the other escrow exceptions.
   - If none applies, it returns indeterminate. The missing_facts entry is "determination:AR-0x:<id>".
   - The details keep escrow_required true and the computed coverage.
   - An undecided AR-01 never claims the business-purpose exception.

6. Latest flood determination: with one row, the rule does not read determination_date. With several rows, the latest date wins, and on a tie the later row in stable order wins. A missing date then gives indeterminate.

7. NFIP limit key from residential_units: 1 to 4 gives residential_1_4_building, 5 or more gives other_residential_building, and 0 gives non_residential_building. An absent residential_units gives indeterminate. The year of the annual table is ctx.as_of.year, as the step file says. The loan transaction year could be argued instead.

8. Not built:
   - The nonperforming-loan escrow exception (a comment explains why).
   - The small-lender escrow exception of 614.4935: the specification does not list it.
   - Private policy acceptance, which is checked at the closing gate.

9. required_coverage is quantized to 2 places ("250000.00").
