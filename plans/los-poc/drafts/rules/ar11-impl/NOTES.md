1. No extension CSV files: every fact and parameter that the rule reads is in attributes.csv, attributes.d/a09-rules-base.csv or parameters/base.csv.

2. Issue to write (I may not write docs/spec/issues): b11-ar11-scope-of-financing-posture-test, kind gap, spec_ids [AR-11]. The specification gives no numeric test for full_time / part_time / essentially_other_than_farming. The rule takes the underwriter's recorded `party.farming_posture`, and it gives `agricultural_income_share` for the file only. The same issue says that the district 15 percent limit of 12 CFR 613.3010(b) (processing and marketing borrowers that supply under 20 percent of throughput) is tracked by the funding bank and is not checked.

3. Assumptions:
- AR-10 `similar_entity_participation` also gives `not_applicable`, because 613.3005 governs farmers only.
- An AR-10 outcome that the rule does not know gives `indeterminate`.
- AR-10 `indeterminate` gives missing_facts ("determination:AR-10:<app>",). This is the same form as AR-03.
- When AR-10 details have no `party_id`, the rule finds the principal applicant as architecture section 9 says.

4. permitted_purposes follows the order of the step file and the specification: ["agricultural", "mortgage", "family"]. It is not sorted. The ID list purpose_allocation_ids_outside_scope is sorted.

5. Percentages and shares are given as text with 4 places: "0.6000" and "15.0000". The cap compare uses multiplication, so exactly at the cap passes.
- A rural home application with no credit request uses the existing rural home loans only.
- The base must not be 0 or less. If it is, the rule raises MissingFact on the parameter.

6. Income share:
- The rule reads the income lines with default=None. If a line lacks `amount` or `agricultural`, the share is "". It does not make the rule indeterminate, because the share is information only.
- A statement with no period_end ranks as the oldest.
- `use_of_proceeds` is read only for allocations outside the scope (default None), to name the use in the rationale.

7. The full_time posture reads no purpose allocations. With that posture none can be outside the scope.

8. Cites depend on the branch:
- farmer: 613.3005;
- rural home: 613.3030(d)(2);
- other classes: 613.3005 and 613.3010(b).
