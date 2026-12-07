1. New parameters (most likely repair point for the tests). Architecture section 9 forbids threshold numbers in a rule. The step file names only rural_area_max_population and farm_related_service_income_pct, but the processing or marketing paths need three more thresholds (50, 25 and 20 percent). No parameter in base.csv fits. attribution_control_* belong to the lending limit and must not be reused. I added pm_majority_ownership_pct (50), pm_minority_ownership_pct (25) and pm_minority_throughput_pct (20) in parameters/b10-ar10-eligibility-class.csv. A test helper must supply them, together with the other two parameters, in percent: Decimal("50"), Decimal("25"), Decimal("20"), Decimal("50") and 2500. If a test omits them, the processing or marketing tests (except direct extension) give indeterminate with a missing parameter. The rule turns percents into ratios (value / 100) because the facts are Ratio values (0.5, 0.24).

2. Processing or marketing path 1 is not a separate path. The specification lists "producer supplies some throughput" (613.3010(a)(1)). A producer already passes the farmer test, so the rule does not build that path. The step file lists only the four other paths.

3. Rural home: absent residential_units. The rule reads an absent residential_units as "no dwelling on this collateral". So with no dwelling the class fails with no missing fact, as the step file says. A real dwelling that lacks the unit count therefore gives ineligible, not indeterminate. This is a possible issue (gap): the catalog has no clear "is a dwelling" fact for this test. collateral_type is a candidate. When several collaterals exist, a collateral that lacks a fact gives indeterminate only if no other collateral passes.

4. Rural home: other checks.
- "Not a farmer" holds by the order of the tests.
- The system-wide check for an existing Farm Credit System rural home loan is the fact other_fcs_rural_home_loan. It is read only when a qualifying dwelling exists. Absent or Unknown gives indeterminate.

5. furnishes_farm_related_services.
- Absent: not this class (step file).
- Unknown: indeterminate (DT-1; the more restrictive reading).

6. Classes and dependencies not used.
- similar_entity_participation (613.3300) is in the EligibilityClass code set but not in the AR-10 table. It is not built. This is a possible issue (gap).
- AR-01 is not read.

7. Principal applicant.
- No notice recipient and no applicant or borrower row: indeterminate, naming application:<id>:notice_recipient_party_id.
- An application_party row with no role: indeterminate.

8. Result fields.
- details "path" is empty for ineligible, because no test passed. The rationale says whether the person test failed.
- The rural home path text is "rural_home_principal_residence".
- cites are the four sections on every result.
