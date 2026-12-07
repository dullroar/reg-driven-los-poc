No extension CSV files are needed. Every fact and parameter that the rule reads is in the catalog. The one exception is the two annual-table names, which are built in the code and carry the ignore comment.

Points that need a specification issue. I could not write `docs/spec/issues/`, so the engineer must write them.

1. Bridge loan term. The value of 12 months is a module constant, `BRIDGE_LOAN_MAX_TERM_MONTHS`. This breaks the "no threshold in code" rule. No parameter exists, and the step file does not list one. If the rule read a new parameter, tests written from the step file would not supply it and would get `indeterminate`. Proposal: add the parameter `hpml_bridge_loan_max_term_months` (regulatory, 12, V, 12 CFR 1026.35(b)(2)(i)(C), (c)(2)(vi)).

2. Conforming limit (128). Specification 1.2 says the limit is by year, units and area. The catalog has only `baseline_1_unit`. In high-cost areas, and for 2 to 4 units, this makes some conforming loans "jumbo" and gives them the higher 2.5 threshold. That is the less restrictive result, so it needs an issue (gap). Proposal: add area and unit keys to `annual_tables.csv`.

3. AR-02 not decided. A linked collateral whose AR-02 is `indeterminate`, or whose `principal_dwelling_reg_z` is missing or `Unknown`, gives `indeterminate` (missing fact `determination:AR-02:<collateral_id>`). This applies only when no other linked collateral is the principal dwelling. It is the more restrictive reading; `not_applicable` would be the other reading. The flag counts as true when it is `True` or `"Y"`.

4. Several principal-dwelling collaterals. The first link in child order decides the lien position. The specification is silent on this case.

5. Several `pricing_terms` rows. The row with the latest `rate_set_date` is used. On a tie, the later child in order wins.

6. Small-creditor parameter. `hpml_small_creditor_escrow_exempt` must be exactly `Y` to exempt. `N` or `Unknown` keeps escrow required (OI-02).

7. Qualified mortgage. Only the flag on the credit request is read. The institution parameter `qualified_mortgage_lending` is not read (OI-08).

8. Manufactured homes. The exemption is coded as in the step file: a manufactured home not attached to real property. The "manufactured-home alternatives" of 1026.35(c)(2)(viii) are not built, which is the restrictive choice because the appraisal stays required.

9. Second-appraisal exemptions. The exemptions of 1026.35(c)(4)(vii) (for example inheritance, divorce, a government seller, a rural county) are not built. This is the restrictive choice.

10. Percent parameters. `hpml_second_appraisal_pct_1` and `_pct_2` are percents (10, 20), so the factor is `1 + pct/100`. The step file text `(1 + pct_1)` assumed a fraction; I followed the parameter unit. `Decimal(...)` wraps the value, so an `int` in a test also works.

11. Read order (decides which fact `missing_facts` names):
   - AR-03, then `credit_form`, then the links with AR-02;
   - then `rate_set_date` of each pricing term, then `rate_spread`, then `lien_position`;
   - then the loan amount (first lien only);
   - then, for an HPML only, the escrow flags, then the appraisal flags and `collateral_type`, then `use_of_proceeds`, then the seller facts.
   No `pricing_terms` child gives `credit_request:<id>:pricing_terms`. No amount fact gives `credit_request:<id>:requested_amount`.

12. Details content:
   - `not_applicable` and the explicit `indeterminate` results carry all eight keys with empty texts and False.
   - A subordinate-lien HPML has `escrow_required` False and `escrow_exemption` empty.
   - An `indeterminate` result that comes from a `MissingFact` raised through `evaluate` has empty details. This is a limit of the contract.
