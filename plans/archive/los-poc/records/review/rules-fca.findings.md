# Review findings: rules-fca (AR-10 to AR-16, AR-19)

### R1 AR-15 counts an absent existing exposure as zero

- Kind: code
- Specification: AR-15, Part II section 5: "`borrower_total` = unpaid principal of all loans and leases + undisbursed commitments + purchased interests + loans attributed from related borrowers". Section 3.14: `party.existing_exposure` (Money, class M). DT-1: "`indeterminate` is treated as the most restrictive outcome for gating." Architecture section 9: "Every other fact is read without a default, so that an absent or `Unknown` fact gives `indeterminate`."
- Code: `src/los/rules/ar15_lending_limit.py`, `lending_limit`:
  `total = ctx.fact("party", party_id, "existing_exposure", default=ZERO)` and
  `total += ctx.fact("party", related_id, "existing_exposure", default=ZERO)`
- Problem: When no exposure fact is recorded for a borrower or for an attributed related party, the rule uses 0.00. The borrower total is then only the new commitment, and the rule gives `within_limit`. A real exposure that nobody keyed in does not block the commitment. The specification requires `indeterminate`, which G-03 treats as a blocker.
- Test: `lending_limit_base` 200000000.00, `lending_limit_pct` 15. Application APP1 with one `application_party` row (role `borrower`) for party P1. P1 has no `existing_exposure` fact. Credit request CR1 with `requested_amount` 3000000.00. Expected: `indeterminate` with missing fact `party:P1:existing_exposure`. The code gives `within_limit`. Second case: P1 `existing_exposure` 27500000.00, relationship P1 to B (`owns`, `ownership_pct` 0.6000), B has no `existing_exposure` fact. Expected: `indeterminate` with `party:B:existing_exposure`. The code counts B as 0.00.
- Confidence: high

### R2 AR-16 applies one NFIP limit to the whole collateral and does not compute each building

- Kind: code
- Specification: Part III, "Answer to OI-05: required flood coverage is capped at insurable value. With several buildings, compute each, add, and cap the total at the loan balance." `docs/institution/decisions.md` OI-05: "Required coverage is the lesser of the principal balance and the NFIP maximum for the building, which is capped at insurable value." The parameter `flood_cap_at_insurable_value` is `true` (base.csv, decision OI-05). AR-16 step 4: "`required_coverage` is at least the lesser of the outstanding principal balance of the loan and the maximum NFIP limit for the property type."
- Code: `src/los/rules/ar16_flood.py`, `flood` and `_nfip_limit_key`:
  `limit_key = _nfip_limit_key(ctx, collateral_id)` (chosen from `collateral.residential_units`, one key for all structures)
  `required = min(loan_amount, nfip_limit)`
  `required = min(required, insurable)` where `insurable` is the sum of all structures.
- Problem: The rule takes one NFIP maximum for the collateral (500,000 for a non-residential collateral, 250,000 for a collateral with 1 to 4 units) and compares it with the sum of all insurable values. With the adopted OI-05 method, each building gets the lesser of its own NFIP maximum (by its own kind and use) and its insurable value, and the sum is capped at the loan amount. With several buildings the code requires too little coverage. A farm collateral with a house and a large barn also gets the 1 to 4 family limit for the barn.
- Test: Collateral C1 `commercial_real_estate`, `has_structure` Y, `residential_units` 0. Structures S1 (`building`, `residential_use` N, `detached_from_primary_residence` N, `insurable_value` 400000.00) and S2 (same, `insurable_value` 300000.00). Flood determination in SFHA, community participates. Credit request `note_amount` 1000000.00, `term_months` 240. As-of year 2027. Expected `required_coverage` 700000.00 (400,000 + 300,000, under the loan of 1,000,000). The code gives 500000.00.
- Confidence: high

### R3 AR-10 treats an absent unit count as "no dwelling" and classes a rural home applicant as ineligible

- Kind: code
- Specification: AR-10 rural home row: "Individual, not a farmer; single-family, moderately priced dwelling in a rural area; owner-occupied principal residence". DT-1. The module docstring itself: "A required fact that is absent or `Unknown` gives `indeterminate`: the rule does not skip to the next class, because a skip can turn an eligible applicant into an ineligible one."
- Code: `src/los/rules/ar10_eligibility_class.py`, `_rural_home_collateral`:
  `if ctx.fact("collateral", collateral_id, "residential_units", default=0) != 1:` / `continue`
- Problem: An absent `residential_units` fact is read as 0. The collateral is skipped, no collateral passes, no missing fact is kept, and the outcome is `ineligible` with the denial reason `ineligible_borrower_part_613`. The specification requires `indeterminate` until the unit count is known.
- Test: Party P1 `individual`, `citizenship_status` `us_citizen`, `owns_agricultural_land` N, `produces_agricultural_products` N, no `pm_` facts, no `furnishes_farm_related_services` fact, `other_fcs_rural_home_loan` N. Application APP1 with `notice_recipient_party_id` P1, credit request CR1, link L1 to collateral C1 with `occupancy` `principal_residence`, `population_of_place` 2000, `moderately_priced` Y and no `residential_units`. Expected: `indeterminate` with missing fact `collateral:C1:residential_units`. The code gives `ineligible`.
- Confidence: high

### R4 AR-10 skips the processing-or-marketing and farm-related service classes when their facts are absent

- Kind: code
- Specification: Architecture section 9: "Every other fact is read without a default, so that an absent or `Unknown` fact gives `indeterminate`." DT-1. AR-10 row "Ineligible: None of the above. Deny with reason `ineligible_borrower_part_613`". Module docstring: "the rule does not skip to the next class".
- Code: `src/los/rules/ar10_eligibility_class.py`:
  `_processing_marketing_path`: `if all(value is None for value in (direct, ownership, control, throughput, representation)):` / `return None`
  `_farm_related_service_scope`: `furnishes = ctx.fact("party", party_id, "furnishes_farm_related_services", default=None)` and `if furnishes != YES:` / `return None` (an absent fact returns None; only `Unknown` raises)
- Problem: When the farmer test fails and no `pm_` fact and no `furnishes_farm_related_services` fact is recorded, the rule decides that the applicant is not of these classes and, for a legal entity, gives `ineligible`. An eligible processing or marketing operation or farm-related service business, whose facts were not collected, is classed ineligible and gets a denial reason. The comment says a step file allows it; the architecture (binding) and the module docstring do not.
- Test: Party P1 `legal_entity`, `formation_jurisdiction` `us_state`, `owns_agricultural_land` N, `produces_agricultural_products` N, no `pm_` facts, no `furnishes_farm_related_services` fact. Expected: `indeterminate` with missing fact `party:P1:furnishes_farm_related_services` (or the first `pm_` fact). The code gives `ineligible` with `denial_reason` `ineligible_borrower_part_613`.
- Confidence: medium

### R5 AR-13 accepts the "lien not required" exemption on a statutorily required lien

- Kind: code
- Specification: AR-13: "Lien taken in abundance of caution; lien not statutorily required and taken for other reasons; ... Valuation suffices; exemption basis documented in the file". Section 3.5 `COLLATERAL_LINK.statutorily_required_lien` (Bool, M, 015).
- Code: `src/los/rules/ar13_collateral_evaluation_type.py`, `_exemption_basis`:
  `CLAIMS_TAKEN_AS_STATED = ("lien_not_required_other_reasons", "subsequent_transaction", "us_agency_guaranteed")`
  `if claim in CLAIMS_TAKEN_AS_STATED:` / `return claim`
- Problem: The claim `lien_not_required_other_reasons` is accepted without a read of `statutorily_required_lien`, a fact that the catalog holds. The abundance-of-caution claim is checked against `taken_in_abundance_of_caution`, but this claim is not checked against its fact. A long-term real estate loan whose lien the statute requires gets `valuation` in place of an appraisal.
- Test: Link L1 with `appraisal_exemption_claimed` `lien_not_required_other_reasons` and `statutorily_required_lien` true; collateral `farm_real_estate`; credit request `transaction_value` 1500000.00; AR-01 `consumer`; AR-05 any decided outcome with no appraisal flag. Expected: `appraisal_certified`, `exemption_basis` empty. The code gives `valuation` with `exemption_basis` `lien_not_required_other_reasons`. With `statutorily_required_lien` absent: expected `indeterminate`.
- Confidence: medium

### R6 AR-19 does not count dependence on real estate rental as dependence on the property

- Kind: code
- Specification: AR-19 condition 3: "Repayment depends on future income, sale proceeds or refinancing of that property." Section 3.6 `repayment_sources[]`: "`depends_on_collateral_sale`, `depends_on_refinancing`, `depends_on_real_estate_rental`" (019, 139).
- Code: `src/los/rules/ar19_hvcre.py`, `_repayment_depends_on_property`: the dict `flags` holds only `depends_on_collateral_sale`, `depends_on_refinancing` and `depends_on_future_income_of_property`.
- Problem: Rental income of the financed property is future income of that property. A source that depends only on rental (`depends_on_real_estate_rental` Y, the other three N) gives `not_hvcre` with `repayment_not_dependent`. The exposure is then reported with the wrong risk weight (capital too low).
- Test: Credit request CR1 `note_amount` 2000000.00, `expected_closing_date` 2027-06-01, link to `commercial_real_estate` collateral (`residential_units` 0, `agricultural_land` N, `income_producing` N), `adc_for_income_producing_property` Y, one repayment source with `depends_on_real_estate_rental` Y and `depends_on_collateral_sale`, `depends_on_refinancing`, `depends_on_future_income_of_property` N, `ltv_within_supervisory_limit` N. Expected: `hvcre`, `risk_weight_pct` 150. The code gives `not_hvcre` with exclusion `repayment_not_dependent`.
- Confidence: medium

### R7 AR-19 reads absent or Unknown exclusion facts as "No" and gives `hvcre`

- Kind: code
- Specification: DT-1; section 0.3 `Tri`: "'Unknown' is a legal state and is never defaulted to `N`". Architecture section 9: "Every other fact is read without a default, so that an absent or `Unknown` fact gives `indeterminate`."
- Code: `src/los/rules/ar19_hvcre.py`: `_contributed_capital_exclusion` reads `ltv_within_supervisory_limit`, `contribution_before_first_advance`, `capital_retention_required_by_contract` with `default=None` and tests `!= "Y"`; `_existing_income_producing` reads `income_producing` and `cash_flow_supports_permanent_financing` with `default=None`; `_one_to_four_family` reads `residential_units` and `dwelling_share_of_collateral_value` with `default=None`; `_agricultural_land` reads `agricultural_land` with `default=None`. With `default`, `ctx.fact` returns `Unknown` as it is, so `Unknown != "Y"`.
- Problem: An `Unknown` or absent fact of an exclusion makes the exclusion fail, and the outcome is a decided `hvcre` with the risk weight 150. The specification requires `indeterminate` until the fact is known. The capital classification of 148 and 149 then rests on facts that nobody collected.
- Test: Acceptance test AT-18, third case (2000000.00 loan, `as_completed_value` 4000000.00, `borrower_contributed_capital` 600000.00, `contribution_before_first_advance` Y, `capital_retention_required_by_contract` Y), with `ltv_within_supervisory_limit` `Unknown`. Expected: `indeterminate` with missing fact `credit_request:CR1:ltv_within_supervisory_limit`. The code gives `hvcre`.
- Confidence: medium

### R8 AR-14 takes the newest statement of any type, so a balance sheet hides the farm income

- Kind: code
- Specification: AR-14: "The attribute `gross_cash_farm_income` is derived from the agricultural income lines of the financial statement (3.6)." Section 4: `financial_statement.statement_type` is `balance_sheet`, `income_statement`, `cash_flow`, `tax_return`.
- Code: `src/los/rules/ar14_ybs.py`, `_gross_cash_farm_income`: the newest statement by `period_end` among all `financial_statement` children, then `return ctx.fact("financial_statement", newest, "gross_cash_farm_income")`. The same choice is in `src/los/rules/ar11_scope_of_financing.py`, `_agricultural_income_share` (information only).
- Problem: A balance sheet has no income lines, so it has no derived `gross_cash_farm_income`. When the newest statement of an obligor is a balance sheet, the rule is `indeterminate` although an income statement or a tax return holds the value. The small flag is never set, and G-07 cannot assign YBS flags.
- Test: Party P1 (only primary obligor, individual, `date_of_birth` 1980-01-01, `year_began_farming` 2000). Statement FS1 `tax_return`, `period_end` 2026-12-31, `gross_cash_farm_income` 200000.00. Statement FS2 `balance_sheet`, `period_end` 2027-02-28, no `gross_cash_farm_income`. Expected: `small` true, outcome `ybs`. The code gives `indeterminate` with `financial_statement:FS2:gross_cash_farm_income`.
- Confidence: medium

### R9 AR-14 and AR-15 use party relationships that have ended

- Kind: code
- Specification: Section 3.2: "`effective_from`, `effective_to` | Date | Ownership changes over time; never overwrite". AR-14: flags "evaluated at the loan transaction date". AR-15 attribution uses the relationships of 3.2.
- Code: `src/los/rules/ar14_ybs.py`, `_influential_owners`, and `src/los/rules/ar15_lending_limit.py`, `_attributed_party_ids` and `_attributes`: each row of `ctx.children("party", ..., "party_relationship")` is used; neither reads `effective_from` or `effective_to`.
- Problem: An ownership or control relationship that ended before the date (or starts after it) still attributes exposure (AR-15) or makes an owner a tested individual (AR-14). The borrower total can be too high (a wrong block) and a loan can be flagged young or beginning through a former owner.
- Test: AR-15: borrower A `existing_exposure` 20000000.00; relationship A to B `owns`, `ownership_pct` 0.6000, `effective_to` 2026-01-31; B `existing_exposure` 10000000.00; new commitment 3000000.00; base 200000000.00, as-of 2027-03-01. Expected: B not attributed, total 23000000.00, `within_limit`. The code gives 33000000.00, `over_limit`. AR-14: closely held entity E signs; relationship O to E `owns`, `material_influence` Y, `effective_to` 2026-01-31; O born 1995-01-01. Expected: O is not tested. The code tests O and sets `young` true.
- Confidence: medium

### R10 AR-16 treats the detached-structure exemption as all or nothing

- Kind: code
- Specification: AR-16 step 3: "If designated and not exempt (...; a non-residential detached structure that is part of a residential property), coverage must be in force for the term." Part III answer to OI-05: "With several buildings, compute each, add".
- Code: `src/los/rules/ar16_flood.py`, `_exemption`: `if structure_ids and all(_detached_non_residential(ctx, structure_id) for structure_id in structure_ids):` / `return "detached_non_residential_structure"`; `_insurable_value` sums every structure.
- Problem: (a) The exemption belongs to the structure. When a residence and a detached non-residential barn secure the loan, the barn is exempt, but the code keeps its insurable value in the cap sum and requires more coverage than the rule. (b) When every structure is detached and non-residential, the code exempts the whole loan without a check that the collateral is a residential property (a primary residence is part of it).
- Test: (a) Collateral `dwelling_1_4`, `residential_units` 1; S1 `residential_use` Y, `detached_from_primary_residence` N, `insurable_value` 200000.00; S2 `residential_use` N, `detached_from_primary_residence` Y, `insurable_value` 100000.00; SFHA, participates; `note_amount` 400000.00, `term_months` 360; cap on. Expected `required_coverage` 200000.00 (S2 exempt). The code gives 250000.00. (b) Collateral `farm_real_estate`, `residential_units` 0, one structure `residential_use` N, `detached_from_primary_residence` Y. Expected: `designated_loan`. The code gives `exempt`.
- Confidence: medium for (a), low for (b)

### R11 AR-15 reads an absent voting share as "no control" when the ownership share is below the threshold

- Kind: code
- Specification: AR-15: "Attribute a related borrower's loans when any of these holds: ... control." Section 1.2: "Attribution: control | 50% or more of stock; or 25% or more of voting stock plus a listed control condition". DT-1.
- Code: `src/los/rules/ar15_lending_limit.py`, `_attributes`, kind `owns`:
  `if ownership is None and voting is None:` / `raise MissingFact(...)` / `return voting is not None and _voting_control(ctx, relationship_id, voting)`
- Problem: With `ownership_pct` below 50 percent and no `voting_pct`, the rule returns "not attributed" without a test of the second control path. A 30 percent owner with a control condition (AT-13) is not attributed when the voting share was not keyed in.
- Test: Relationship A to B `owns`, `ownership_pct` 0.3000, no `voting_pct`, `control_condition_met` Y. Expected: `indeterminate` with missing fact `party_relationship:<id>:voting_pct`. The code does not attribute B.
- Confidence: low

### R12 AR-13 does not ask for income documentation when repayment depends on the income of the property

- Kind: code
- Specification: AR-13: "Where transaction value exceeds $250,000 and the real estate supports the principal repayment source, the income and debt-servicing capacity of the property must be documented (§ 614.4265(c))."
- Code: `src/los/rules/ar13_collateral_evaluation_type.py`, `_depends_on_real_estate`: reads only `depends_on_collateral_sale` and `depends_on_real_estate_rental` of the rank 1 source.
- Problem: A primary source that depends on the future income of the property (`depends_on_future_income_of_property` Y, for example a property that operates a business) is real estate that supports the repayment source, but the rule sets `income_capacity_documentation_required` to false.
- Test: `transaction_value` 600000.00; collateral `commercial_real_estate`; AR-01 `consumer`; rank 1 source with `depends_on_future_income_of_property` Y, `depends_on_collateral_sale` N, `depends_on_real_estate_rental` N. Expected: `appraisal_licensed_or_certified` and `income_capacity_documentation_required` true. The code gives false.
- Confidence: low

### R13 AR-19 holds the 50 percent dwelling share as a number in the code

- Kind: code
- Specification: Architecture section 9: "A rule never holds a threshold. It reads `ctx.param("name")`." Appendix: "A step that needs a parameter that is not in this list adds it in `data/reference/parameters/<step-id>.csv` with a source". AR-19: "the dwelling is at least 50% of appraised collateral value".
- Code: `src/los/rules/ar19_hvcre.py`: `DWELLING_SHARE_MINIMUM = Decimal("0.5")`.
- Problem: The comment says the step file fixes the list of parameters, but the architecture lets a step add a parameter in its own file (step b10 did so for AR-10). The threshold is not effective-dated and is not recorded in `params_read` (IC-7).
- Test: A check that `ar19_hvcre.py` contains no numeric threshold literal, and that the AR-19 determination records a dwelling-share parameter in its inputs.
- Confidence: low

### R14 AR-19 gives the 1-4 family exclusion to a land-improvement loan that has one other small use

- Kind: code
- Specification: AR-19 exclusion: "1–4 family residential property where the dwelling is at least 50% of appraised collateral value (land-improvement-only loans do not qualify)".
- Code: `src/los/rules/ar19_hvcre.py`, `_one_to_four_family`: `known_uses = {use for use in _uses_of_proceeds(ctx, credit_request_id) if use is not None}` / `return bool(known_uses - {"develop_land"})`
- Problem: Any use other than `develop_land`, also an incidental one (`closing_costs`), makes the loan qualify. A loan that in substance only improves land gets the exclusion.
- Test: Collateral `dwelling_1_4`, `residential_units` 1; `dwelling_share_of_collateral_value` 0.6000; allocations `develop_land` 900000.00 and `closing_costs` 10000.00; `note_amount` 910000.00; `adc_for_income_producing_property` Y; repayment `depends_on_collateral_sale` Y; no other exclusion. Expected: the 1-4 family exclusion does not apply; outcome `hvcre`. The code gives `not_hvcre` with `one_to_four_family`.
- Confidence: low

### R15 The specification does not say where an "operation financed" is located (AR-12)

- Kind: specification
- Specification: AR-12: "Operations financed | Wholly within chartered territory ..." and "Data: location of headquarters and of each financed operation". Section 3.5 gives `collateral.county_fips`; architecture section 6 gives the `operations` address type.
- Code: `src/los/rules/ar12_territory.py`, `territory`: operations are only the `operations` addresses of the principal applicant (`operation_ids = by_type.get("operations", [])`); collateral counties are not read.
- Problem: A loan to buy land outside the territory, for an applicant whose recorded operations address is inside, gives `in_territory`. The specification does not say if the location of the land or other collateral that the credit finances counts as an operation financed. The code takes the narrow reading, which is not the more restrictive one.
- Test: Applicant with `operations` address in a chartered county; credit request linked to `farm_real_estate` collateral with `county_fips` outside the territory. The specification must say if the outcome is `in_territory` or `notice_required`.
- Confidence: medium

### R16 AR-14 can count the farm income of an entity twice

- Kind: specification
- Specification: AR-14: "Small: aggregate gross cash farm income of all primary obligors is under $350,000. Include only each party's share of income from operations it partly owns. If only the entity signs, use the entity's income."
- Code: `src/los/rules/ar14_ybs.py`, `ybs`: `aggregate = sum((_gross_cash_farm_income(ctx, party_id) for party_id in obligors), Decimal(0))`
- Problem: When an entity and its owner both sign, the entity's income is counted in full on the entity and again as the owner's share on the owner's statement. The specification does not say how to aggregate in this case. The double count can turn a small loan into a not-small loan.
- Test: Entity E (`gross_cash_farm_income` 300000.00) and owner O (100 percent owner; one income line from E of 300000.00 with `ownership_share_pct` 1.0000, so `gross_cash_farm_income` 300000.00) both sign with primary liability. The code gives aggregate 600000.00 and `small` false; the specification must say if the answer is 300000.00 and `small` true.
- Confidence: low

### R17 AR-10 has no test for the class `similar_entity_participation`

- Kind: specification
- Specification: Section 4 `EligibilityClass`: "`similar_entity_participation` (§ 613.3300)". The AR-10 table has no row for this class.
- Code: `src/los/rules/ar10_eligibility_class.py`, `OUTCOMES` lacks the class; `src/los/rules/ar11_scope_of_financing.py`, `OTHER_CLASSES` names it.
- Problem: A participation with a similar entity can never be classified, so such a loan is `ineligible`. The specification must add the test or take the code out of the set.
- Test: None until the specification gives the test.
- Confidence: medium

### R18 AR-16 lacks the structure facts and allocation method for a loan with several properties

- Kind: specification
- Specification: AR-16 and OI-05 require a property type limit for each building and a cap at the loan balance.
- Code: `src/los/rules/ar16_flood.py`, `flood`, receives one collateral link. Section 3.5 gives a unit count at the collateral level.
- Problem: Structure records cannot distinguish unit counts or flood zones within one property. The specification does not assign the loan balance cap across links.
- Test: A loan has two links with covered buildings, and the sum of their limits exceeds the loan balance. An allocation test needs an explicit rule for each link's share.
- Confidence: high
