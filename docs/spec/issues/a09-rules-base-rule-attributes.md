---
id: a09-rules-base-rule-attributes
spec_ids: ["3.4", "AR-01", "AR-04", "AR-05", "AR-08", "AR-10", "AR-11", "AR-12", "AR-13", "AR-14", "AR-15", "AR-16", "AR-18", "AR-19", "OI-07"]
kind: gap
status: applied
---
## What the specification says

Section 3 lists the facts of the data model. Section 5 gives the decision tables of the rules AR-01 to AR-19.

## The problem

The rules read facts that section 3 does not name. Without a name, a rule cannot read the fact, and no screen can collect it. Examples are the flag "reverse mortgage" for AR-04 and the documented analysis of the primary purpose for AR-01 (OI-07).

## What this step did (the working assumption, the more restrictive reading)

This step adds 47 attributes in `data/reference/attributes.d/a09-rules-base.csv` and the code set `party.farming_posture` in `data/reference/code_sets.d/a09-rules-base.csv`. The attributes by rule:

- AR-01: `credit_request.primary_purpose_analysis` (Record: `conclusion`, `reasons`, `analyst_user_id`).
- AR-04: `credit_request.reverse_mortgage`, `collateral.cooperative_unit`.
- AR-05: `credit_request.bridge_loan`, `initial_construction_of_dwelling`, `pace_financing`, `qualified_mortgage`, `streamlined_refinance`.
- AR-08: `credit_request.temporary_financing`, `credit_request.fiduciary_capacity`.
- AR-10: `collateral.population_of_place`, `collateral.moderately_priced`; `party.owns_agricultural_land`, `produces_agricultural_products`, `pm_eligible_ownership_pct`, `pm_eligible_voting_or_management_control`, `pm_throughput_supplied_pct`, `pm_board_or_management_representation`, `pm_direct_extension_of_eligible_operation`, `furnishes_farm_related_services`, `farm_related_service_income_share`, `other_fcs_rural_home_loan`.
- AR-11: `party.farming_posture`, `application.speculation_attestation`.
- AR-12: `application.territory_notice_sent_on`, `territory_concurrence_received_on`, `territory_board_policy_basis`.
- AR-13: `credit_request.transaction_value`, `collateral_link.appraisal_exemption_claimed`.
- AR-14: `credit_request.expected_closing_date`.
- AR-15: `party.existing_exposure`, `party_relationship.control_condition_met`.
- AR-16: `credit_request.home_equity_line`, `collateral.state_owned_self_insured`, `collateral.association_paid_flood_policy`, `collateral_link.senior_lien_flood_coverage_adequate`.
- AR-18: `pricing_terms.materially_less_favorable_terms`.
- AR-19: `credit_request.adc_for_income_producing_property`, `dwelling_share_of_collateral_value`, `cash_flow_supports_permanent_financing`, `ltv_within_supervisory_limit`, `as_completed_value`, `borrower_contributed_capital`, `contribution_before_first_advance`, `capital_retention_required_by_contract`.

A flag that claims an exemption counts as false when absent. This is the more restrictive reading.

## Proposed change to the specification

Add these attributes to the tables of section 3 (3.3, 3.4, 3.5, 3.1, 3.2 and 3.7 by entity), with the obligation class and the requirement IDs of the CSV file. Add the code set `party.farming_posture` to section 4.

## Resolution

Applied. New section 3.14 lists the attributes, one row each, with type, class, requirement and rule. It also holds `expected_closing_date` and `lien_position_confirmed`. The code set `party.farming_posture` is in section 4. The rule that an absent exemption flag counts as false is in the intro of 3.14. A list of the attributes by rule was not repeated in the tables of 3.1 to 3.7, to keep one place for them.
