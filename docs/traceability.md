| ID | Title | State | Code or data | Tests |
| --- | --- | --- | --- | --- |
| 088 | Part 613 splits two things the first version merged: processing or marketing operations (§ | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar10_eligibility_class.py | - |
| 081 | Quarterly HMDA reporting applies only to very large reporters (at least 60,000 covered loa | done | src/los/workflow/gates/g08.py | - |
| 079 | Three more clocks sit behind the 30-day request window: 15 days' advance notice of the rev | done | src/los/services/review.py | tests/api/test_reviews.py, tests/services/test_decision.py, tests/services/test_review.py |
| 121 | Monitoring information is required for credit "primarily for the purchase or refinancing o | done | src/los/rules/ar07_reg_b_appraisal_and_monitoring.py | - |
| 001 | Unique application identifier | done | data/reference/attributes.csv, data/reference/attributes.d/c04-application-number.csv, src/los/services/intake.py | tests/api/test_application_number.py, tests/db/test_loader.py, tests/services/test_intake.py, tests/test_catalog.py |
| 002 | Unique loan, commitment and note identifiers | done | data/reference/attributes.csv | - |
| 003 | Applicant legal name and identity | done | data/reference/attributes.csv | - |
| 004 | Applicant type: individual, partnership, corporation, trust, LLC, etc. | done | data/reference/attributes.csv | tests/workflow/test_gates_g05_g07.py |
| 005 | Party roles: applicant, co-applicant, primary obligor, guarantor, collateral owner | done | data/reference/attributes.csv | - |
| 006 | Ownership interests and relationships between parties | done | data/reference/attributes.csv, src/los/services/relationships.py | tests/api/test_relationships.py, tests/services/test_relationships.py |
| 007 | Applicant address and contact information | done | data/reference/attributes.csv | - |
| 008 | Loan purpose, including multiple purposes and allocation of proceeds | done | data/reference/attributes.csv | - |
| 009 | Agricultural, business, commercial or consumer purpose | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar01_primary_purpose.py | - |
| 010 | Requested credit amount | done | data/reference/attributes.csv | - |
| 011 | Approved amount, commitment amount and final note amount | done | data/reference/attributes.csv | - |
| 012 | Collateral type: land, dwelling, commercial building, equipment, livestock, crops, etc. | done | data/reference/attributes.csv | - |
| 013 | Collateral physical location and property address | done | data/reference/attributes.csv | - |
| 014 | Property use and occupancy, including principal residence | done | data/reference/attributes.csv, src/los/rules/ar02_dwelling_flags.py | - |
| 015 | Lien position and security interest | done | data/reference/attributes.csv, data/reference/attributes.d/c13-closing.csv | - |
| 016 | Property and collateral values, valuation dates and methods | done | data/reference/attributes.csv, data/reference/attributes.d/a09-evaluation-evidence.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar13_collateral_evaluation_type.py, src/los/services/valuation.py | tests/reports/test_ar13_income_capacity_status.py, tests/services/test_valuation.py |
| 017 | Applicant income and revenue, by source | done | data/reference/attributes.csv | - |
| 018 | Assets, liabilities, expenses and existing obligations | done | data/reference/attributes.csv | - |
| 019 | Repayment sources, including dependence on collateral sale or refinancing | done | data/reference/attributes.csv | - |
| 020 | Credit history, credit scores and source of credit information | done | data/reference/attributes.csv, src/los/services/credit_bureau.py | tests/api/test_credit_reports.py, tests/services/test_credit_bureau.py, tests/web/test_credit_reports.py |
| 021 | Application, completion, decision, consummation and funding dates | done | data/reference/attributes.csv, src/los/workflow/events.py | tests/workflow/test_events.py, tests/workflow/test_tasks.py |
| 022 | Action taken: approved, denied, withdrawn, incomplete, approved but not accepted, originat | done | data/reference/attributes.csv, src/los/workflow/gates/g01_g04.py, src/los/workflow/states.py | tests/workflow/test_decision.py, tests/workflow/test_states.py |
| 023 | Specific reasons for denial or other adverse action | done | data/reference/attributes.csv, data/reference/attributes.d/c12-gates-decision.csv, src/los/services/decision.py, src/los/services/scorecard.py, src/los/workflow/gates/g01_g04.py | tests/api/test_scorecard.py, tests/services/test_decision.py, tests/services/test_decision_h05a.py, tests/services/test_scorecard.py, tests/web/test_decision.py |
| 024 | Loan product, term, amortization, maturity and payment frequency | done | data/reference/attributes.csv | - |
| 025 | Interest rate, rate type, index, margin and adjustment terms | done | data/reference/attributes.csv | - |
| 026 | Fees, points, charges, credits and third-party costs | done | data/reference/attributes.csv | - |
| 027 | Guarantees, insurance and other credit enhancements | done | data/reference/attributes.d/b01-spec-credit-structure.csv, data/reference/attributes.d/b02-guarantees.csv, src/los/services/guarantees.py | tests/api/test_b02_guarantee_lineage.py |
| 028 | Originating institution, branch, loan officer and approval authority | done | data/reference/attributes.d/b01-spec-credit-structure.csv, data/reference/attributes.d/c03-assignment.csv, src/los/services/intake.py, src/los/services/organizations.py | tests/api/test_assignment.py, tests/api/test_b03_organization.py, tests/services/test_intake.py, tests/test_catalog.py |
| 029 | Supporting documentation, source, effective date and verification status | done | src/los/facts.py | - |
| 030 | Regulatory applicability, exemptions and documented rationale | done | src/los/rules/determinations.py, src/los/rules/engine.py | tests/rules/test_determinations.py |
| 031 | Open-end versus closed-end credit | done | data/reference/attributes.csv | - |
| 032 | Purchase, refinance, construction, improvement or operating credit | done | data/reference/attributes.csv | - |
| 033 | Dwelling type, construction method and number of units | done | data/reference/attributes.csv, src/los/rules/ar02_dwelling_flags.py | - |
| 034 | Manufactured housing and underlying land ownership | done | data/reference/attributes.csv | - |
| 035 | Property state, county and census tract | done | data/reference/attributes.csv | - |
| 036 | Existing liens and outstanding secured obligations | done | data/reference/attributes.csv | - |
| 037 | Loan-to-value and combined loan-to-value ratios | done | data/reference/attributes.csv, src/los/services/valuation.py | tests/services/test_valuation.py |
| 038 | Debt-to-income ratio, where applicable | done | data/reference/attributes.d/t11-dti.csv, src/los/calc/dti.py, src/los/reports/hmda_fig_rows.py | tests/api/test_t11_dti.py, tests/api/test_t11_dti_reliance.py, tests/calc/test_t11_dti.py, tests/demo/test_portfolio.py |
| 039 | Debt-service coverage and repayment capacity | done | data/reference/attributes.csv, data/reference/attributes.d/h05a-decision-services.csv, src/los/services/underwriting.py | tests/services/test_underwriting.py |
| 040 | Borrower equity and capital contributions | done | src/los/rules/ar19_hvcre.py | - |
| 041 | Industry, agricultural commodity and business activity classifications | done | data/reference/attributes.d/b01-spec-credit-structure.csv, src/los/reports/classification.py | tests/demo/test_compliance_marks.py, tests/reports/test_b04_classification_report.py |
| 042 | Credit risk rating and supporting analysis | done | data/reference/attributes.csv, data/reference/attributes.d/b01-spec-credit-structure.csv, data/reference/attributes.d/b06-risk-rating.csv, data/reference/attributes.d/d04-scorecard.csv, src/los/operations/risk_assessments.py, src/los/services/decision.py | tests/api/test_a15_receipt_narrative.py, tests/api/test_b06_rating_assessment.py, tests/api/test_scorecard.py, tests/services/test_b06_rating.py, tests/services/test_decision.py, tests/test_catalog.py, tests/web/test_decision.py |
| 043 | Probability of default and loss severity inputs, where methodology requires them | done | data/reference/attributes.csv | - |
| 044 | Total borrower and related-party credit exposure | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar15_lending_limit.py | - |
| 045 | Lending limit calculation and available capacity | done | src/los/rules/ar15_lending_limit.py | - |
| 046 | Policy exceptions, justification and approval | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, data/reference/attributes.d/h05a-decision-services.csv, src/los/services/underwriting.py | tests/services/test_underwriting.py |
| 047 | Balloon payments, interest-only periods and negative amortization provisions | done | data/reference/attributes.csv | - |
| 048 | Prepayment penalties and contractual prepayment provisions | done | data/reference/attributes.csv | - |
| 049 | Rate-lock date and final pricing determination | done | data/reference/attributes.csv, src/los/services/pricing.py | tests/api/test_notices_fees.py, tests/services/test_pricing.py |
| 050 | Annual percentage rate (APR) | done | data/reference/attributes.csv, data/reference/attributes.d/t05-apr-irregular.csv, data/reference/attributes.d/t06-loan-calculations.csv, src/los/calc/apr.py, src/los/calc/loan_calculations.py, src/los/services/pricing.py | tests/api/test_t05_apr_pricing.py, tests/api/test_t06_loan_calculations.py, tests/calc/test_calc.py, tests/calc/test_t05_appendix_j.py, tests/calc/test_t06_loan_calculations.py, tests/services/test_pricing.py, tests/services/test_t05_dated_pricing.py, tests/services/test_t06_finance_charge.py |
| 051 | Average prime offer rate (APOR), reference date and source | done | data/reference/attributes.csv, src/los/calc/apor.py, src/los/services/pricing.py | tests/calc/test_calc.py, tests/services/test_pricing.py |
| 052 | APR/APOR spread | done | data/reference/attributes.csv, src/los/calc/apor.py, src/los/services/pricing.py | tests/calc/test_calc.py, tests/services/test_pricing.py |
| 053 | Appraiser qualifications and independence | done | data/reference/attributes.csv, data/reference/attributes.d/a09-evaluation-evidence.csv, src/los/operations/valuations.py, src/los/rules/ar13_collateral_evaluation_type.py, src/los/services/valuation.py | tests/api/test_appraiser.py, tests/services/test_valuation.py, tests/web/test_appraiser.py |
| 054 | Appraisal delivery date and evidence of delivery | done | data/reference/attributes.csv, src/los/services/valuation.py | tests/services/test_valuation.py |
| 055 | Joint-credit intent and authority to sign | done | data/reference/attributes.csv, src/los/rules/ar_joint_intent.py | tests/api/test_joint_intent_offer.py, tests/reports/test_regimes.py, tests/workflow/test_joint_intent_offer.py |
| 056 | Receipt of applicant name, income, SSN for credit report, property address, estimated prop | done | data/reference/attributes.csv, src/los/services/facts.py, src/los/workflow/events.py | tests/services/test_facts.py, tests/workflow/test_events.py |
| 057 | Loan Estimate generation and delivery | done | data/reference/attributes.d/t01-spec-trid.csv, src/los/services/disclosures.py, src/los/workflow/fees.py | tests/api/test_t03_provider_list.py, tests/workflow/test_t03_fee_model.py |
| 058 | Intent to proceed, including date and method | done | data/reference/attributes.csv, src/los/workflow/fees.py, src/los/workflow/gates/g01_g04.py | tests/services/test_t05_dated_pricing.py, tests/workflow/test_fees.py, tests/workflow/test_gates_g01_g04.py |
| 059 | Application completeness determination | done | data/reference/attributes.csv, src/los/services/intake.py | tests/api/test_applications.py, tests/services/test_intake.py |
| 060 | Notification of incomplete application | done | src/los/rules/ar06_reg_b_notice_regime.py | - |
| 061 | Notification of credit decision | done | data/reference/attributes.csv, src/los/rules/ar06_reg_b_notice_regime.py, src/los/services/decision.py | tests/services/test_decision.py |
| 062 | Adverse-action notice and supporting reasons | done | src/los/rules/ar06_reg_b_notice_regime.py | - |
| 063 | Counteroffer, acceptance and expiration tracking | done | data/reference/attributes.csv, src/los/rules/ar06_reg_b_notice_regime.py, src/los/services/decision.py | tests/services/test_decision.py, tests/workflow/test_decision.py |
| 064 | Notice of right to receive appraisal copies | done | src/los/rules/ar07_reg_b_appraisal_and_monitoring.py | - |
| 065 | Copies of appraisals and written valuations | done | data/reference/attributes.csv, src/los/rules/ar07_reg_b_appraisal_and_monitoring.py | tests/services/test_disclosures.py |
| 066 | HPML appraisal-rights disclosure | done | src/los/services/disclosures.py | - |
| 067 | HPML appraisal copies | done | data/reference/attributes.csv | - |
| 068 | Revised Loan Estimate and documented changed circumstances | done | data/reference/attributes.csv | - |
| 069 | Closing Disclosure delivery and receipt | done | src/los/services/disclosures.py | - |
| 070 | Corrected Closing Disclosure and new waiting period | done | src/los/deadlines/trid.py | tests/services/test_t09_closing_disclosure_dated_apr.py |
| 071 | Farm Credit effective-interest-rate, borrower-stock and interest-rate-review disclosures,  | done | data/reference/attributes.csv, src/los/rules/ar09_fca_eir_disclosure.py | - |
| 072 | Flood hazard determination | done | src/los/deadlines/conditions.py | - |
| 073 | Special flood hazard notification | done | src/los/deadlines/conditions.py, src/los/services/disclosures.py | tests/api/test_a14_flood_completion.py |
| 074 | Required flood insurance coverage | done | src/los/deadlines/conditions.py | - |
| 075 | HPML escrow account establishment | done | src/los/deadlines/conditions.py | - |
| 076 | Risk-based pricing or applicable alternative disclosure | done | src/los/rules/ar18_risk_based_pricing.py | - |
| 077 | Closing-cost tolerance calculations | done | data/reference/attributes.csv, data/reference/attributes.d/t01-spec-trid.csv, src/los/calc/tolerance.py, src/los/workflow/fees.py | tests/api/test_t03_provider_list.py, tests/calc/test_t04_tolerance.py, tests/workflow/test_t03_fee_model.py |
| 078 | Excess-charge refunds and corrected disclosures | done | src/los/deadlines/trid.py | tests/calc/test_t04_tolerance.py |
| 080 | HMDA loan/application register entry | done | data/reference/attributes.d/a02-spec-followups.csv, src/los/reports/hmda.py, src/los/reports/hmda_fig_rows.py, src/los/workflow/gates/g08.py | tests/api/test_hmda_filing.py, tests/api/test_hmda_lar.py, tests/api/test_t11_dti_reliance.py, tests/reports/test_hmda_fig_monitoring.py, tests/reports/test_hmda_lar.py, tests/reports/test_reports.py |
| 082 | Regulatory document retention and disposition | done | data/reference/retention_rules.csv, src/los/retention.py | tests/test_rdd_retention_committee.py, tests/test_retention.py |
| 083 | Eligible borrower classification | done | data/reference/attributes.csv, src/los/rules/ar10_eligibility_class.py | - |
| 084 | Bona fide farmer or rancher determination | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar10_eligibility_class.py | - |
| 085 | Full-time/part-time agricultural involvement | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar11_scope_of_financing.py | - |
| 086 | Agricultural and nonagricultural income breakdown | done | data/reference/attributes.csv, src/los/rules/ar11_scope_of_financing.py | - |
| 087 | Permissible agricultural and nonagricultural financing purposes | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar11_scope_of_financing.py | - |
| 089 | Rural housing eligibility and qualifying location | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar10_eligibility_class.py | - |
| 090 | Chartered territory and out-of-territory lending authority | done | data/reference/attributes.d/a09-rules-base.csv, data/reference/attributes.d/t17-territory.csv, src/los/rules/ar12_territory.py | - |
| 091 | Required borrower stock or participation certificates | done | data/reference/attributes.csv | - |
| 092 | Stock purchase amount and at-risk disclosure | done | data/reference/attributes.csv | - |
| 093 | FCA effective interest rate (EIR), disclosed instead of the TILA APR on loans not subject  | done | data/reference/attributes.csv, src/los/calc/eir.py, src/los/rules/ar09_fca_eir_disclosure.py, src/los/services/pricing.py | tests/calc/test_calc.py, tests/services/test_pricing.py |
| 094 | Denial or reduction of loan request and review rights | done | src/los/rules/fca_rights_scope.py, src/los/services/decision.py | tests/deadlines/test_s08_fca_projection.py, tests/reports/test_fca_rights_scope.py, tests/services/test_decision.py |
| 095 | Qualifying borrower age or date of birth | done | data/reference/attributes.csv, data/reference/attributes.d/a11-ybs-scope.csv, data/reference/attributes.d/c13-closing.csv, src/los/rules/ar14_ybs.py | - |
| 096 | Years of qualifying agricultural experience | done | data/reference/attributes.csv, data/reference/attributes.d/c13-closing.csv, data/reference/attributes.d/rdd-ybs.csv, src/los/rules/ar14_ybs.py | - |
| 097 | Annual gross cash farm income | done | data/reference/attributes.csv, data/reference/attributes.d/c13-closing.csv, src/los/rules/ar14_ybs.py | - |
| 098 | Material ownership interests in borrower entities | done | data/reference/attributes.csv, src/los/rules/ar14_ybs.py | - |
| 099 | Primary obligor designation | done | data/reference/attributes.csv, src/los/rules/ar14_ybs.py | - |
| 100 | Young farmer classification | done | src/los/rules/ar14_ybs.py | - |
| 101 | Beginning farmer classification | done | src/los/rules/ar14_ybs.py | - |
| 102 | Small farmer classification | done | src/los/rules/ar14_ybs.py | - |
| 103 | YBS determination date and supporting evidence | done | data/reference/attributes.d/a11-ybs-scope.csv, src/los/reports/ybs.py, src/los/workflow/closing.py | tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| 104 | Qualifying loan and commitment counts and amounts | done | src/los/reports/ybs.py | tests/api/test_headless_scenario.py, tests/reports/test_reports.py |
| 105 | Universal Loan Identifier (ULI), or permitted alternative | done | src/los/reports/hmda.py | tests/reports/test_reports.py |
| 106 | Preapproval request indicator | deferred: The HMDA preapproval indicator is not built; a real system needs the field on the application and the HMDA edit. | - | - |
| 107 | Conventional, FHA, VA or other applicable loan type | deferred: The HMDA loan type (conventional, FHA, VA) is not built; a real system needs the field and its edit. | - | - |
| 108 | Applicant and co-applicant ethnicity, race, sex and age | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv | tests/reports/test_hmda_fig_monitoring.py, tests/reports/test_hmda_lar.py, tests/reports/test_reports.py |
| 109 | Demographic information collection method | done | data/reference/attributes.csv | tests/reports/test_hmda_fig_monitoring.py, tests/reports/test_hmda_lar.py |
| 110 | HOEPA status | deferred: HOEPA status is not determined; a real system needs the HOEPA coverage test and its reporting field. | - | - |
| 111 | Purchaser type | deferred: The HMDA purchaser type is not built; a real system needs the sale record and the field. | - | - |
| 112 | Credit scoring model | done | data/reference/attributes.csv | - |
| 113 | Automated underwriting system and result | deferred: The automated underwriting system and its result are not recorded; a real system needs the field and the HMDA edit. | - | - |
| 114 | Mortgage loan originator NMLSR identifier | done | data/reference/attributes.d/b01-spec-credit-structure.csv, src/los/operations/originators.py | tests/api/test_b03_originator_recording.py |
| 115 | Direct versus indirect application channel | done | data/reference/attributes.csv | - |
| 116 | Initially payable to reporting institution indicator | deferred: The HMDA initially-payable indicator is not built; a real system needs the field and its edit. | - | - |
| 117 | Reverse mortgage indicator | deferred: The reverse mortgage indicator is not built; a real system needs the product flag and the HMDA field. | - | - |
| 118 | Multifamily affordable housing unit count | deferred: The multifamily affordable-unit count is not built; a real system needs the field and its edit. | - | - |
| 119 | Specific disclosure-derived cost fields | done | src/los/reports/hmda_cost_fields.py | tests/api/test_hmda_closing_disclosure_facts.py |
| 120 | Applicable HMDA exclusions, including agricultural-purpose and most business-purpose loans | deferred: The HMDA exclusion tests are only partly built (AR-08 and the business-purpose flag); the full exclusion rules are not. | - | - |
| 122 | Applicant ethnicity, race and sex | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv | - |
| 123 | Applicant marital status and age | done | data/reference/attributes.csv | tests/reports/test_reports.py |
| 124 | Applicant notification of voluntary furnishing | done | data/reference/attributes.csv | - |
| 125 | Applicant election not to furnish information | done | data/reference/attributes.csv | - |
| 126 | Visual observation/surname collection indicator, as applicable | done | data/reference/attributes.csv | - |
| 127 | Protected information access and permitted-use controls | done | src/los/monitoring.py, src/los/reports/hmda.py | tests/reports/test_hmda_fig_monitoring.py, tests/reports/test_hmda_lar.py, tests/reports/test_reports.py |
| 128 | Applicable conforming loan limit | done | src/los/rules/ar05_hpml.py | - |
| 129 | Applicable APR/APOR threshold | done | src/los/rules/ar05_hpml.py | - |
| 130 | HPML determination and exemption basis | done | src/los/rules/ar05_hpml.py | - |
| 131 | Escrow applicability and exemption basis | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar05_hpml.py | - |
| 132 | Estimated property taxes and insurance obligations | done | src/los/calc/escrow.py, src/los/operations/escrow.py | tests/api/test_t07_escrow.py, tests/calc/test_t07_escrow.py, tests/deadlines/test_conditions.py |
| 133 | Seller acquisition date and acquisition price, where applicable | done | data/reference/attributes.csv, data/reference/attributes.d/t12-atr-qm.csv, src/los/rules/ar05_hpml.py | - |
| 134 | Property resale price and elapsed ownership period | done | data/reference/attributes.csv, data/reference/attributes.d/t12-atr-qm.csv, src/los/rules/ar05_hpml.py | - |
| 135 | Additional appraisal requirement or exemption | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar05_hpml.py | - |
| 136 | Required interior-inspection evidence | done | data/reference/attributes.csv | - |
| 137 | Acquisition, development and construction financing indicator | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar19_hvcre.py | - |
| 138 | Real property development/improvement characteristics | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar19_hvcre.py | - |
| 139 | Projected income, sale or refinancing dependency | done | data/reference/attributes.csv, src/los/rules/ar19_hvcre.py | - |
| 140 | Qualifying agricultural land exclusion | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar19_hvcre.py | - |
| 141 | Qualifying one- to four-family residential exclusion | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar19_hvcre.py | - |
| 142 | Existing income-producing property exclusion | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar19_hvcre.py | - |
| 143 | Appraised as-completed property value or permitted alternative | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv | - |
| 144 | Applicable regulatory LTV limit | done | data/reference/attributes.d/a09-rules-base.csv | - |
| 145 | Qualifying borrower-contributed capital amount and type | done | data/reference/attributes.d/a09-rules-base.csv, data/reference/attributes.d/c13-closing.csv | - |
| 146 | Borrower capital contribution percentage | done | src/los/rules/ar19_hvcre.py | - |
| 147 | Contractual retention of required contributed capital | done | data/reference/attributes.d/a09-rules-base.csv | - |
| 148 | HVCRE classification and exclusion rationale, including the under-$500,000 and pre-2025 ex | done | src/los/rules/ar19_hvcre.py | - |
| 149 | Regulatory risk weight | done | src/los/rules/ar19_hvcre.py | - |
| 150 | HVCRE reclassification criteria and evidence | done | data/reference/attributes.d/b01-spec-credit-structure.csv, data/reference/attributes.d/b05-hvcre-reclassification.csv, src/los/services/hvcre_reclassification.py | tests/services/test_b07_hvcre_effective.py |
| 151 | Building or mobile-home collateral indicator | done | data/reference/attributes.csv, src/los/rules/ar16_flood.py | - |
| 152 | Standard Flood Hazard Determination Form | done | data/reference/attributes.csv | - |
| 153 | FEMA map/panel identifier and effective date | done | data/reference/attributes.csv | - |
| 154 | Special Flood Hazard Area designation | done | data/reference/attributes.csv | - |
| 155 | Flood insurance availability/community participation | done | data/reference/attributes.csv | - |
| 156 | Designated-loan determination | done | src/los/rules/ar16_flood.py | - |
| 157 | Applicable flood insurance exemption | done | data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar16_flood.py | - |
| 158 | Insurable value of covered improvements | done | data/reference/attributes.csv | - |
| 159 | Applicable NFIP coverage limit | done | data/reference/attributes.d/fzd-transfer.csv, src/los/rules/ar16_flood.py | - |
| 160 | Required flood insurance amount | done | data/reference/attributes.csv, src/los/rules/ar16_flood.py | tests/rules/test_ar16_loan_flood.py, tests/rules/test_engine.py |
| 161 | Actual coverage, carrier, policy and effective date | done | data/reference/attributes.csv, data/reference/attributes.d/c13-closing.csv | - |
| 162 | Private flood insurance acceptance determination | deferred: The catalog records the private flood policy acceptance basis but the product does not determine acceptance before closing. | data/reference/attributes.csv, data/reference/attributes.d/fzd-transfer.csv | tests/workflow/test_s09_flood_coverage.py |
| 163 | Flood hazard notice and receipt evidence | done | data/reference/attributes.csv | - |
| 164 | Flood insurance escrow determination | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, src/los/rules/ar16_flood.py, src/los/rules/engine.py | tests/acceptance/test_at_15.py, tests/api/test_determinations.py, tests/rules/test_a04_flood_escrow_projection.py, tests/rules/test_ar16_escrow.py |
| 165 | Flood determination and insurance monitoring arrangements | done | data/reference/attributes.csv | - |
| 166 | Identity verification and supporting evidence | done | data/reference/attributes.csv | - |
| 167 | Identity theft red flags | done | data/reference/attributes.csv | - |
| 168 | Address discrepancy detection and resolution | deferred: The catalog records an address discrepancy notice and resolution but the product does not detect or resolve discrepancies. | data/reference/attributes.csv | - |
| 169 | Fraud alert and active-duty alert status | done | data/reference/attributes.csv | - |
| 170 | Fraud mitigation actions and disposition | done | data/reference/attributes.csv | - |
| 171 | Consumer reporting agency identification | done | data/reference/attributes.csv, src/los/rules/ar17_fcra_adverse_action.py, src/los/services/credit_bureau.py | tests/api/test_credit_reports.py, tests/services/test_credit_bureau.py, tests/web/test_credit_reports.py |
| 172 | Credit score date and relevant adverse factors | done | data/reference/attributes.csv, src/los/rules/ar17_fcra_adverse_action.py, src/los/services/credit_bureau.py | tests/api/test_credit_reports.py, tests/services/test_credit_bureau.py, tests/web/test_credit_reports.py |
| 173 | Consumer report usage in credit decision | done | data/reference/attributes.csv, data/reference/attributes.d/d03-report-use.csv, src/los/notices/render.py, src/los/rules/ar17_fcra_adverse_action.py, src/los/services/decision.py, src/los/workflow/decision.py | tests/api/test_decisions.py, tests/api/test_scorecard.py, tests/notices/test_n01_n03.py, tests/rules/test_ar17.py, tests/services/test_decision.py, tests/test_catalog.py, tests/web/test_credit_reports.py, tests/web/test_decision.py |
| 174 | Risk-based pricing determination | done | data/reference/attributes.csv, data/reference/attributes.d/a09-rules-base.csv, data/reference/attributes.d/d03-report-use.csv, src/los/rules/ar18_risk_based_pricing.py, src/los/services/pricing.py | tests/api/test_decisions.py, tests/rules/test_ar18.py, tests/services/test_pricing.py, tests/test_catalog.py, tests/web/test_credit_reports.py |
| 175 | Applicable disclosure or exception determination | done | src/los/rules/ar18_risk_based_pricing.py | - |
| 176 | Relevant party tax residency and tax classification | done | data/reference/attributes.csv | - |
| 177 | Taxpayer identification number | deferred: Tax ID is stored as plain text. The facts operation masks all but the last four characters in its displays. Encryption and a complete display security review are deferred by the owner on 2026-12-09. [P] | data/reference/attributes.csv | - |
| 178 | W-9 or applicable W-8 certification | done | data/reference/attributes.csv | - |
| 179 | Foreign financial institution or nonfinancial foreign entity status | done | data/reference/attributes.csv | - |
| 180 | GIIN and substantial US owner information, where required | done | data/reference/attributes.csv | - |
| 181 | Withholdable-payment determination | deferred: FATCA withholdable-payment determination is not built; a real system needs the payee classification and the payment type. | - | - |
| 182 | Withholding and reporting classification | deferred: FATCA withholding and reporting classification is not built; a real system needs the withholding agent rules and the reports. | - | - |
| 240 | Assess consumer credit and each obligated consumer at the transaction, with recorded evide | done | data/reference/attributes.d/c04-spec-mla.csv, src/los/operations/mla_coverage_draft.py, src/los/operations/mla_spouse_private.py, src/los/rules/ar21_mla_coverage.py | tests/api/test_mla_coverage_draft.py |
| 241 | Preserve the source, date, method and outcome of each covered-borrower check, and assess a | done | data/reference/attributes.d/c04-spec-mla.csv, src/los/operations/mla_coverage_draft.py, src/los/operations/mla_spouse_private.py, src/los/rules/ar21_mla_coverage.py | tests/api/test_mla_own_method_draft.py |
| 242 | Calculate MAPR on the prescribed charges; a covered extension must not exceed 36 percent. | done | data/reference/attributes.d/c04-spec-mla.csv | tests/calc/test_c06_mapr_draft.py |
| 243 | Assess each applicable prohibited term from actual terms and evidence. | done | data/reference/attributes.d/c04-spec-mla.csv | - |
| 244 | Provide required written and oral disclosures at or before obligation. | done | data/reference/attributes.d/c04-spec-mla.csv | - |
| 245 | Preserve request, consumer, actor, source and delivery lineage; distinguish simulated evid | done | src/los/operations/mla_disclosure_private.py | - |
| 246 | Apply coverage and unresolved evidence to offer and closing gates. | done | src/los/workflow/gates/mla_mapr_draft.py | - |
| 247 | Surface applicable MLA duties and evidence gaps in the compliance file. | done | src/los/reports/compliance_file.py | - |
| 183 | Initial amortized cost basis | done | data/reference/attributes.csv | - |
| 184 | Original principal and initial disbursement | done | data/reference/attributes.csv | - |
| 185 | Deferred origination fees and costs | done | data/reference/attributes.csv | - |
| 186 | Contractual cash-flow schedule | done | src/los/calc/cashflow.py | - |
| 187 | Unfunded commitment amount | done | data/reference/attributes.csv | - |
| 188 | Unconditional cancellation rights | done | data/reference/attributes.csv | - |
| 189 | Expected funding of applicable commitments | deferred: Expected funding of commitments for CECL is not built; a real system needs a funding model. | - | - |
| 190 | Portfolio and common-risk-characteristic segmentation | done | data/reference/attributes.csv | - |
| 191 | Individual versus collective evaluation determination | deferred: The CECL individual versus collective evaluation determination is not built; a real system needs the pooling policy. | - | - |
| 192 | Expected prepayments and contractual-life assumptions | deferred: CECL prepayment and contractual-life assumptions are not built; a real system needs the assumption set. | - | - |
| 193 | Collateral recovery and guarantee assumptions | deferred: CECL collateral recovery and guarantee assumptions are not built; a real system needs the loss model. | - | - |
| 194 | Initial expected credit loss calculation | deferred: The CECL initial expected credit loss calculation is not built; a real system needs the full loss model. | - | - |
| 195 | Applicable model, methodology and assumption versions | done | data/reference/attributes.csv | - |
| 196 | Origination vintage | done | data/reference/attributes.csv | - |
| 197 | Original underwriting and credit-risk snapshot | done | src/los/workflow/closing.py | tests/workflow/test_closing.py |
| 198 | Documented origination authorization | done | data/reference/attributes.csv | - |
| 199 | Approval authority and delegated lending limits | done | data/reference/attributes.csv, data/reference/delegations.csv, src/los/workflow/decision.py | tests/api/test_scorecard.py, tests/services/test_decision.py |
| 200 | Segregation of incompatible duties or compensating controls | done | data/reference/attributes.csv, data/reference/attributes.d/h05a-decision-services.csv, src/los/controls.py, src/los/services/decision.py, src/los/workflow/decision.py | tests/services/test_decision_h05a.py |
| 201 | Approved terms versus executed-note reconciliation | done | data/reference/attributes.csv, src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/web/test_closing.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| 202 | Executed-note versus booked-loan reconciliation | done | data/reference/attributes.csv, src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| 203 | Authorized disbursement and payment recipient | done | data/reference/attributes.csv, data/reference/attributes.d/c13-closing.csv, src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/web/test_closing.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| 204 | Loan accounting classification | done | data/reference/attributes.csv | - |
| 205 | General ledger account mapping | done | data/reference/attributes.csv | - |
| 206 | Accounting transaction and effective dates | done | data/reference/attributes.csv | - |
| 207 | Interest accrual basis and calculation parameters | done | data/reference/attributes.csv | - |
| 208 | Origination fee accounting treatment | done | data/reference/attributes.csv | - |
| 209 | Borrower stock accounting treatment | deferred: Borrower stock accounting treatment is not built; stock purchases are only checked at G-05. A real system needs the accounting policy and ledger entries. | - | - |
| 210 | Participation ownership and allocation | done | data/reference/attributes.csv | - |
| 211 | Source-to-target data lineage | done | src/los/facts.py | - |
| 212 | Data changes, authorization and audit history | done | data/reference/attributes.csv, src/los/facts.py | - |
| 213 | Interface completeness and accuracy controls | done | src/los/reports/interfaces.py | - |
| 214 | Control exceptions, resolution and approval | done | src/los/controls.py | - |
| 215 | Loan subledger-to-general-ledger reconciliation | deferred: Subledger-to-general-ledger reconciliation is not built; the interface batch control (IC-5) is. A real system needs the ledger feed. | - | - |
| 216 | Regulatory loan-purpose classification | deferred: The Call Report regulatory loan-purpose classification is not built; a real system needs the report code lists. | - | - |
| 217 | Applicable Call Report loan category | done | data/reference/attributes.csv | - |
| 218 | On/off-balance-sheet exposure classification | deferred: The on and off-balance-sheet exposure classification is not built; a real system needs the capital reporting rules. | - | - |
| 219 | Regulatory exposure amount | done | data/reference/attributes.csv | - |
| 220 | Regulatory capital risk-weight classification | done | data/reference/attributes.csv | - |
| 221 | Qualifying guarantees and credit risk mitigation | deferred: Qualifying guarantees and credit risk mitigation for capital are not built; a real system needs the capital rules. | - | - |
| 222 | Loan participation purchased/sold classification | done | data/reference/attributes.csv | - |
| 223 | Retained exposure and recourse obligations | deferred: Retained exposure and recourse obligations are not built; a real system needs the sale and participation records. | - | - |
| 224 | Related borrower and concentration classifications | deferred: Related-borrower and concentration classifications for reporting are not built; a real system needs the reporting groups. | - | - |
| 225 | Accounts and exposures reporting data | deferred: The accounts and exposures reporting data are not built; a real system needs the full Call Report extract. | - | - |
| 226 | Request-scoped federally related mortgage loan coverage and independently evidenced exempt | done | data/reference/attributes.d/c01-spec-respa.csv, src/los/operations/respa_evidence.py, src/los/rules/ar20_respa_coverage.py | tests/api/test_respa_evidence.py, tests/rules/test_ar20.py |
| 227 | Written homeownership counseling list and its source and provision evidence | done | src/los/deadlines/respa_counseling.py, src/los/operations/respa_counseling.py | tests/api/test_respa_counseling.py |
| 228 | Special information booklet and separate GFE/HUD-1 paths when applicable | done | src/los/deadlines/respa_x_projection.py | tests/api/test_c03_respa_x_manual.py |
| 229 | Affiliated-business referral and disclosure evidence | done | data/reference/attributes.d/c01-spec-respa.csv, src/los/deadlines/respa_referral_projection.py, src/los/operations/respa_referral.py | tests/api/test_respa_referral_projection_draft.py |
| 230 | Permitted and prohibited settlement-service conduct; disclosure preparation charges | done | src/los/deadlines/respa_preparation.py, src/los/workflow/respa_fee_guard.py | - |
| 231 | Escrow analysis and limits | done | src/los/calc/escrow.py, src/los/operations/escrow.py | tests/api/test_t07_escrow.py, tests/calc/test_t07_escrow.py |
| 232 | Initial escrow account statement | done | src/los/deadlines/escrow_statement.py, src/los/operations/escrow.py | tests/api/test_t07_escrow.py, tests/deadlines/test_t07_escrow_statement.py |
| F-1 | Every collected value is stored as a fact with: value, as_of_date, source (applicant-state | done | src/los/facts.py | tests/api/test_facts.py, tests/api/test_purpose_analysis.py, tests/test_facts.py |
| F-2 | Facts are never overwritten. A change creates a new version with superseded_at, changed_by | done | src/los/facts.py | tests/db/test_schema.py, tests/db/test_views.py, tests/test_facts.py |
| F-3 | No regulatory classification is keyed in directly. Each is produced by a rule (Section 5)  | done | src/los/facts.py, src/los/rules/determinations.py, src/los/workflow/tasks.py | tests/api/test_application_number.py, tests/api/test_determinations.py, tests/api/test_override_transition_race.py, tests/rules/test_determinations.py, tests/services/test_b07_hvcre_effective.py, tests/test_facts.py, tests/workflow/test_tasks.py |
| F-4 | When a fact changes, every determination that used it is re-evaluated, and any change in o | done | src/los/rules/engine.py | tests/api/test_notices_fees.py, tests/api/test_purpose_analysis.py, tests/deadlines/test_rows_once.py, tests/rules/test_engine.py |
| MI-1 | Whether to request is decided by AR-07 and AR-08, never by staff discretion. | done | src/los/monitoring.py, src/los/services/disclosures.py | tests/services/test_disclosures.py, tests/test_monitoring.py, tests/web/test_decision.py |
| MI-2 | No underwriting, pricing or decision rule, screen or report may read this store. Read acce | done | src/los/monitoring.py, src/los/rules/sources.py | tests/api/test_compliance_file.py, tests/api/test_monitoring.py, tests/api/test_operation_roles.py, tests/db/test_views.py, tests/reports/test_compliance_file.py, tests/reports/test_hmda_lar.py, tests/reports/test_hmda_lineage_locked.py, tests/reports/test_reports.py, tests/rules/test_sources.py, tests/test_monitoring.py, tests/web/test_compliance_file.py |
| DT-1 | indeterminate is treated as the most restrictive outcome for gating. A loan cannot close o | done | src/los/deadlines/conditions.py, src/los/rules/determinations.py, src/los/workflow/gates/__init__.py, src/los/workflow/tasks.py | tests/acceptance/test_at_15.py, tests/api/test_determinations.py, tests/api/test_facts.py, tests/deadlines/test_conditions.py, tests/deadlines/test_conditions_applicability.py, tests/reports/test_fca_rights_scope.py, tests/reports/test_regimes.py, tests/reports/test_reports.py, tests/rules/test_a04_flood_escrow_projection.py, tests/rules/test_base.py, tests/rules/test_determinations.py, tests/rules/test_engine.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g01_g04.py, tests/workflow/test_gates_g05_g07.py, tests/workflow/test_tasks.py |
| CD-1 | § 614.4150(i) requires documentation, for each loan, of compliance with underwriting stand | done | src/los/services/underwriting.py, src/los/workflow/decision.py | tests/api/test_decisions.py, tests/services/test_decision.py, tests/services/test_underwriting.py, tests/workflow/test_decision.py |
| CD-2 | The decider may not be the same user who entered the financial facts or ordered the valuat | done | src/los/controls.py, src/los/workflow/decision.py | tests/workflow/test_decision.py |
| AR-01 | Primary purpose (009) [V for the exemption text; U for the commentary factors] | done | src/los/rules/ar01_primary_purpose.py | tests/api/test_purpose_analysis.py, tests/rules/test_ar01.py |
| AR-02 | Dwelling flags (014, 033) | done | src/los/rules/ar02_dwelling_flags.py | tests/rules/test_ar02.py |
| AR-03 | Regulation Z coverage [V] | done | src/los/rules/ar03_reg_z_coverage.py | tests/rules/test_ar03.py |
| AR-04 | TRID [V] | done | src/los/rules/ar04_trid_coverage.py | tests/api/test_notices_fees.py, tests/rules/test_ar04.py |
| AR-05 | HPML (128–136) [V] | done | data/reference/attributes.d/rdd-pricing.csv, data/reference/attributes.d/t12-atr-qm.csv, src/los/operations/valuations.py, src/los/rules/ar05_hpml.py | tests/acceptance/test_a16_focused_evidence.py, tests/api/test_hpml_pending_appraisal.py, tests/calc/test_calc.py, tests/deadlines/test_conditions.py, tests/rules/test_ar05.py, tests/rules/test_mortgage_policy_rdd.py, tests/web/test_applications.py, tests/workflow/test_hpml_closing_evidence.py |
| AR-06 | Regulation B notice regime (060–063) [V] | done | src/los/rules/ar06_reg_b_notice_regime.py | tests/rules/test_ar06.py |
| AR-07 | Regulation B appraisal copies and monitoring information [V] | done | src/los/rules/ar07_reg_b_appraisal_and_monitoring.py | tests/acceptance/test_a16_focused_evidence.py, tests/rules/test_ar07.py, tests/rules/test_ar08.py |
| AR-08 | HMDA (105–120) [V for transaction tests; institution test per OI-01] | done | src/los/rules/ar08_hmda.py | tests/acceptance/test_a16_focused_evidence.py, tests/api/test_reports.py, tests/rules/test_ar08.py |
| AR-09 | FCA effective interest rate disclosure (071, 093) [V] | done | src/los/rules/ar09_fca_eir_disclosure.py | tests/api/test_notices_fees.py, tests/rules/test_ar09.py, tests/web/test_a13_shared_pricing.py |
| AR-10 | Eligibility class (083–089) [V] | done | src/los/rules/ar10_eligibility_class.py | tests/api/test_applications.py, tests/rules/test_ar10.py |
| AR-11 | Scope of financing and credit posture (084–087) [V] | done | src/los/rules/ar11_scope_of_financing.py | tests/api/test_elig_transfer.py, tests/rules/test_ar11.py, tests/workflow/test_gates_g01_g04.py, tests/workflow/test_gates_g05_g07.py |
| AR-12 | Territory (090) [V] | done | data/reference/attributes.d/t17-territory.csv, src/los/rules/ar12_territory.py | tests/rules/test_ar12.py |
| AR-13 | Collateral evaluation type (016, 053) [V] | done | src/los/rules/ar13_collateral_evaluation_type.py | tests/acceptance/test_a16_focused_evidence.py, tests/reports/test_ar13_income_capacity_status.py, tests/rules/test_ar13.py, tests/workflow/test_gates_g01_g04.py |
| AR-14 | YBS (095–104) [V for the small test and entity look-through; U for exact age and experienc | done | src/los/rules/ar14_ybs.py, src/los/services/facts.py | tests/api/test_applications.py, tests/api/test_headless_scenario.py, tests/api/test_relationships.py, tests/reports/test_reports.py, tests/rules/test_ar14.py, tests/rules/test_engine.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| AR-15 | Lending limit and attribution (044, 045) [V] | done | src/los/rules/ar15_lending_limit.py | tests/api/test_relationships.py, tests/rules/test_ar15.py |
| AR-16 | Flood (151–165) [V] | done | data/reference/attributes.d/a04-flood-escrow.csv, data/reference/attributes.d/s09-flood.csv, src/los/rules/ar16_flood.py, src/los/rules/engine.py, src/los/workflow/gates/g05_g07.py | tests/acceptance/test_a16_focused_evidence.py, tests/acceptance/test_at_15.py, tests/acceptance/test_s09_flood_coverage.py, tests/api/test_a04_flood_escrow_model.py, tests/api/test_determinations.py, tests/api/test_s09_flood_model.py, tests/notices/test_n04_n11.py, tests/rules/test_a04_flood_escrow_projection.py, tests/rules/test_ar16.py, tests/rules/test_ar16_escrow.py, tests/rules/test_ar16_loan_flood.py, tests/rules/test_engine.py, tests/test_a04_flood_escrow_model.py, tests/test_s09_flood_model.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py, tests/workflow/test_s09_flood_coverage.py |
| AR-17 | FCRA adverse action (062, 171–173) [U] | done | src/los/rules/ar17_fcra_adverse_action.py, src/los/workflow/decision.py | tests/api/test_decisions.py, tests/rules/test_ar17.py, tests/services/test_decision.py |
| AR-18 | Risk-based pricing (076, 174, 175) [V in part] | done | src/los/notices/content.py, src/los/rules/ar18_risk_based_pricing.py, src/los/services/disclosures.py, src/los/services/pricing.py | tests/api/test_score_notice_basis.py, tests/api/test_score_notices.py, tests/deadlines/test_s08_score_closure.py, tests/notices/test_n12_n13.py, tests/rules/test_ar18.py |
| AR-19 | HVCRE (137–150) [V] | done | src/los/rules/ar19_hvcre.py | tests/rules/test_ar19.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| AR-20 | RESPA coverage (226) [V in part] | done | src/los/operations/respa_evidence.py, src/los/rules/ar20_respa_coverage.py | tests/api/test_respa_evidence.py, tests/demo/test_portfolio.py, tests/rules/test_ar20.py, tests/rules/test_product_policy_rdd.py |
| AR-21 | — Military Lending Act coverage and assessment (240–247) | done | src/los/operations/mla_coverage_draft.py, src/los/operations/mla_spouse_private.py, src/los/rules/ar21_mla_coverage.py | tests/api/test_mla_coverage_draft.py, tests/api/test_mla_own_method_draft.py, tests/rules/test_product_policy_rdd.py |
| AR-22 | Ability to repay and small-creditor portfolio QM [V] | done | data/reference/attributes.d/t12-atr-qm.csv, src/los/operations/atr.py, src/los/rules/ar22_ability_to_repay.py | tests/api/test_t12_atr.py, tests/demo/test_portfolio.py, tests/rules/test_ar22.py, tests/rules/test_mortgage_policy_rdd.py, tests/test_retention.py |
| WF-1 | Every transition writes an event with actor and time. No state is set directly. | done | src/los/workflow/states.py | tests/workflow/test_closing.py, tests/workflow/test_states.py |
| WF-2 | Entering Denied, ClosedIncomplete, ApprovedNotAccepted, Withdrawn or Booked sets action_ta | done | src/los/workflow/states.py | tests/api/test_facts.py, tests/workflow/test_states.py |
| WF-3 | A reduced-amount approval is both an approval and, under § 617.7300 practice and Reg B cou | done | src/los/workflow/states.py | tests/services/test_decision.py, tests/workflow/test_states.py |
| CAL-1 | Counting starts the day after the trigger. | done | src/los/calendars.py | tests/deadlines/test_engine.py, tests/test_calendars.py |
| CAL-2 | Presumed receipt: a TRID disclosure not given in person is considered received 3 BD-P afte | done | src/los/calendars.py | tests/api/test_notices_fees.py, tests/services/test_disclosures.py, tests/test_calendars.py |
| CAL-3 | Reg B § 1002.14 says "business days" without defining the term in the section. Which calen | done | src/los/calendars.py | tests/test_calendars.py |
| CAL-4 | FCA Part 617 periods are stated in "days"; treat as CD. | done | src/los/calendars.py | tests/test_calendars.py |
| DL-01 | Deliver or mail Loan Estimate | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/engine.py | tests/deadlines/test_engine.py |
| DL-02 | Earliest consummation after Loan Estimate | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/engine.py | tests/deadlines/test_engine.py, tests/deadlines/test_final_status.py, tests/workflow/test_gates_g05_g07.py |
| DL-03 | Deliver or mail written list of settlement providers when shopping is permitted | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/api/test_t03_provider_list.py, tests/deadlines/test_conditions.py, tests/deadlines/test_final_status.py |
| DL-04 | Revised Loan Estimate | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/trid.py | tests/deadlines/test_final_status.py, tests/deadlines/test_trid.py |
| DL-05 | Closing Disclosure received | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/engine.py | tests/deadlines/test_final_status.py, tests/deadlines/test_trid.py, tests/workflow/test_gates_g05_g07.py |
| DL-06 | Corrected Closing Disclosure, new waiting period | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/trid.py, src/los/workflow/gates/g05_g07.py | tests/deadlines/test_final_status.py, tests/deadlines/test_trid.py, tests/services/test_t09_corrected_closing_disclosure_receipt.py |
| DL-07a | Refund of tolerance excess and corrected disclosure | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/engine.py | tests/api/test_a16_at38.py, tests/deadlines/test_trid.py, tests/services/test_t09_closing_disclosure_assembly.py |
| DL-07b | Corrected disclosure for a post-consummation settlement event that changes an amount paid | done | data/reference/deadline_rules/c04-deadlines-engine.csv, src/los/deadlines/trid.py | tests/deadlines/test_trid.py |
| DL-08 | Notify applicant of action taken | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv | tests/deadlines/test_notice_clocks.py, tests/services/test_daily.py |
| DL-09 | Incomplete application: notify of action taken or send written notice of incompleteness | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/services/disclosures.py | tests/api/test_notices_fees.py, tests/deadlines/test_engine.py, tests/deadlines/test_notice_clocks.py |
| DL-09a | Period for applicant to supply missing items | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py, src/los/notices/content.py, src/los/services/daily.py | tests/api/test_notices_fees.py, tests/deadlines/test_notice_clocks.py, tests/services/test_daily.py, tests/services/test_disclosures.py |
| DL-10 | Adverse action notice if counteroffer not accepted or used | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/services/daily.py | tests/deadlines/test_notice_clocks.py, tests/services/test_daily.py |
| DL-11 | Statement of reasons on request | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/api/test_a12_review_completion.py, tests/deadlines/test_notice_clocks.py |
| DL-12 | Regime C: notify of action | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv | tests/deadlines/test_notice_clocks.py |
| DL-13 | Notice of right to receive appraisal copies | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv | tests/deadlines/test_notice_clocks.py |
| DL-14 | Copy of each appraisal and written valuation | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/deadlines/test_final_status.py, tests/deadlines/test_notice_clocks.py, tests/reports/test_regimes.py, tests/workflow/test_gates_g05_g07.py |
| DL-14a | Waiver of the DL-14 timing | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv | tests/deadlines/test_notice_clocks.py |
| DL-14b | Copies when the loan will not close | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/engine.py, src/los/deadlines/notice_clocks.py | tests/api/test_a12_valuation_completion.py, tests/deadlines/test_final_status.py, tests/deadlines/test_notice_clocks.py |
| DL-15 | HPML appraisal disclosure | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/deadlines/test_notice_clocks.py, tests/workflow/test_hpml_closing_evidence.py |
| DL-16 | HPML appraisal copy | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/api/test_a12_valuation_completion.py, tests/deadlines/test_final_status.py, tests/deadlines/test_notice_clocks.py, tests/workflow/test_gates_g05_g07.py, tests/workflow/test_hpml_closing_evidence.py |
| DL-17 | HPML escrow account established | done | data/reference/deadline_rules/c06-deadlines-conditions.csv, src/los/operations/escrow.py | tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_conditions.py, tests/deadlines/test_conditions_applicability.py, tests/workflow/test_hpml_closing_evidence.py |
| DL-18 | FCA written notice of decision | done | data/reference/attributes.d/s08-rights.csv, data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/fca_notice_evidence.py, src/los/deadlines/notice_clocks.py | tests/deadlines/test_notice_clocks.py, tests/deadlines/test_s08_fca_notice_evidence.py, tests/deadlines/test_s08_fca_projection.py, tests/reports/test_fca_rights_scope.py |
| DL-19 | Applicant's written request for review | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/fca_notice_evidence.py, src/los/deadlines/notice_clocks.py | tests/deadlines/test_notice_clocks.py, tests/deadlines/test_s08_fca_notice_evidence.py, tests/deadlines/test_s08_fca_projection.py, tests/reports/test_fca_rights_scope.py |
| DL-20 | Tell applicant when the committee will meet | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/api/test_reviews.py, tests/deadlines/test_notice_clocks.py |
| DL-21 | Committee decision | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/deadlines/test_notice_clocks.py, tests/services/test_review.py |
| DL-22 | List of three approved independent evaluators | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv | tests/deadlines/test_notice_clocks.py |
| DL-23 | Applicant engages an evaluator | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv | tests/api/test_a12_review_completion.py, tests/deadlines/test_notice_clocks.py, tests/reports/test_fca_rights_scope.py |
| DL-24 | EIR disclosure | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/deadlines/test_conditions.py, tests/deadlines/test_s08_lifecycle.py, tests/workflow/test_gates_g05_g07.py |
| DL-25 | Notice of right to request interest-rate review | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/deadlines/test_conditions.py, tests/deadlines/test_rows_once.py, tests/deadlines/test_s08_lifecycle.py, tests/notices/test_n04_n11.py |
| DL-26 | Flood hazard determination on the standard form | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/api/test_a14_flood_completion.py, tests/api/test_a14_flood_duty_recurrence.py, tests/api/test_a16_flood_structure_creation.py, tests/api/test_extra_h09.py, tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_conditions.py, tests/deadlines/test_reversed_evidence.py, tests/deadlines/test_rows_once.py, tests/web/test_a14_flood_duty.py |
| DL-27 | Notice of special flood hazards to borrower | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/api/test_a14_flood_completion.py, tests/api/test_a14_flood_duty_recurrence.py, tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_a14_flood_projection.py, tests/deadlines/test_conditions.py, tests/deadlines/test_notice_clocks.py, tests/deadlines/test_reversed_evidence.py, tests/deadlines/test_rows_once.py |
| DL-28 | Flood insurance in force | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/api/test_a14_flood_duty_recurrence.py, tests/api/test_a14_flood_insurance_recur.py, tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_a14_flood_projection.py, tests/deadlines/test_a16_at29.py, tests/deadlines/test_conditions.py, tests/deadlines/test_reversed_evidence.py |
| DL-29 | Flood escrow notice | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/acceptance/test_a16_focused_evidence.py, tests/acceptance/test_at_15.py, tests/api/test_a04_flood_escrow.py, tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_conditions.py, tests/deadlines/test_reversed_evidence.py, tests/notices/test_a04_flood_escrow_delivery.py, tests/rules/test_ar16_escrow.py |
| DL-30 | Risk-based pricing notice or score disclosure | done | data/reference/deadline_rules/c06-deadlines-conditions.csv, src/los/notices/content.py, src/los/services/disclosures.py | tests/api/test_score_notice_basis.py, tests/api/test_score_notices.py, tests/deadlines/test_conditions.py, tests/deadlines/test_final_status.py, tests/deadlines/test_s08_score_closure.py, tests/deadlines/test_score_approval.py, tests/deadlines/test_score_delivery_routes.py, tests/deadlines/test_score_duty_regression.py, tests/notices/test_n12_n13.py, tests/services/test_disclosures.py, tests/workflow/test_gates_g05_g07.py |
| DL-31 | Record on the loan/application register | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/deadlines/test_notice_clocks.py |
| DL-32 | Annual register submission | done | data/reference/deadline_rules/c05-deadlines-notice-clocks.csv, src/los/deadlines/notice_clocks.py | tests/deadlines/test_notice_clocks.py |
| DL-33 | Territory notice or concurrence | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/api/test_notices_fees.py, tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_conditions.py, tests/workflow/test_gates_g05_g07.py |
| DL-34 | Lending limit check | done | data/reference/deadline_rules/c06-deadlines-conditions.csv | tests/api/test_extra_h09.py, tests/deadlines/test_a03_denied_rows_matrix.py, tests/deadlines/test_a03_lifecycle_policy.py, tests/deadlines/test_conditions.py, tests/workflow/test_gates_g05_g07.py |
| DL-35 | Written counseling list | done | data/reference/deadline_rules/c03-respa-duties.csv, src/los/deadlines/respa_counseling.py, src/los/operations/respa_counseling.py | tests/api/test_respa_counseling.py |
| DL-36 | X special information booklet, when applicable | done | data/reference/deadline_rules/c03-respa-duties.csv, src/los/deadlines/respa_x_projection.py | tests/api/test_c03_respa_x_manual.py |
| DL-37 | X good faith estimate, when applicable | done | data/reference/deadline_rules/c03-respa-duties.csv, src/los/deadlines/respa_x_projection.py | tests/api/test_c03_respa_x_manual.py |
| DL-38 | X HUD-1 settlement statement, when applicable | done | data/reference/deadline_rules/c03-respa-duties.csv, src/los/deadlines/respa_x_projection.py | tests/api/test_c03_respa_x_manual.py |
| DL-39 | Affiliated-business disclosure | done | data/reference/deadline_rules/c03-respa-duties.csv, src/los/deadlines/respa_referral_projection.py, src/los/operations/respa_referral.py | tests/api/test_respa_referral_projection_draft.py |
| DL-41 | Written and oral MLA disclosures | done | data/reference/deadline_rules/c06-mla-disclosure-private.csv | tests/api/test_c06_mla_disclosure_scope_private.py |
| DL-40 | Initial escrow statement | done | data/reference/deadline_rules/t07-escrow-estimate.csv, src/los/deadlines/escrow_statement.py | tests/api/test_t07_escrow.py, tests/deadlines/test_t07_escrow_statement.py, tests/deadlines/test_t07_escrow_timing.py |
| DL-R1 | Each M deadline with a fixed day count gets an internal warning at a configurable lead, an | done | src/los/deadlines/notice_clocks.py | tests/api/test_deadlines_events.py, tests/deadlines/test_notice_clocks.py, tests/deadlines/test_rows_once.py |
| DL-R2 | earliest_consummation_date = the latest of the dates produced by DL-02, DL-04, DL-05, DL-0 | done | src/los/deadlines/engine.py | tests/deadlines/test_engine.py, tests/deadlines/test_final_status.py, tests/workflow/test_gates_g05_g07.py |
| DL-R3 | Waiting-period waivers (§ 1026.19(e)(1)(v), (f)(1)(iv)) require a dated, handwritten-or-ty | done | src/los/deadlines/conditions.py | tests/deadlines/test_conditions.py, tests/test_catalog.py |
| G-01 | Imposing any fee other than a bona fide credit report fee (TRID loans) | done | src/los/workflow/gates/g01_g04.py | tests/api/test_applications.py, tests/workflow/test_fees.py, tests/workflow/test_gates_g01_g04.py |
| G-02 | Requiring verification documents from a consumer (TRID loans) | done | src/los/workflow/gates/g01_g04.py | tests/api/test_documents.py, tests/workflow/test_gates_g01_g04.py |
| G-03 | Credit decision | done | src/los/rules/ar_joint_intent.py, src/los/workflow/gates/g01_g04.py | tests/api/test_decisions.py, tests/api/test_elig_transfer.py, tests/api/test_joint_intent_offer.py, tests/reports/test_regimes.py, tests/services/test_decision.py, tests/web/test_decision.py, tests/workflow/test_decision.py, tests/workflow/test_gates_g01_g04.py, tests/workflow/test_joint_intent_offer.py |
| G-04 | Sending an adverse action notice | done | src/los/services/decision.py, src/los/workflow/gates/g01_g04.py | tests/api/test_decisions.py, tests/services/test_decision_h05a.py, tests/workflow/test_gates_g01_g04.py |
| G-05 | Consummation | done | src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/acceptance/test_at_15.py, tests/acceptance/test_s09_flood_coverage.py, tests/api/test_elig_transfer.py, tests/api/test_respa_evidence.py, tests/deadlines/test_conditions.py, tests/reports/test_regimes.py, tests/services/test_t09_corrected_closing_disclosure_receipt.py, tests/web/test_closing.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py, tests/workflow/test_hpml_closing_evidence.py, tests/workflow/test_joint_intent_offer.py, tests/workflow/test_s09_flood_coverage.py |
| G-06 | Disbursement | done | src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py, tests/workflow/test_s09_flood_coverage.py |
| G-07 | Booking | done | src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/web/test_closing.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| G-08 | HMDA register lock for the quarter | done | src/los/workflow/gates/g08.py | tests/api/test_hmda_filing.py, tests/api/test_hmda_lar.py, tests/api/test_hmda_lock_decisions.py, tests/api/test_reports.py, tests/reports/test_hmda_lar.py, tests/reports/test_reports.py |
| N-01 | Notice of action taken (combined ECOA, FCA, FCRA) | done | data/reference/notices.csv, src/los/notices/render.py | tests/api/test_decisions.py, tests/notices/test_n01_n03.py, tests/notices/test_send.py, tests/services/test_decision.py, tests/test_params.py |
| N-02 | Notice of incompleteness | done | data/reference/notices.csv, src/los/notices/content.py, src/los/notices/render.py, src/los/services/disclosures.py | tests/api/test_notices_fees.py, tests/notices/test_n01_n03.py, tests/notices/test_render.py, tests/services/test_disclosures.py |
| N-03 | Right to receive appraisal copies | done | data/reference/notices.csv, src/los/notices/render.py, src/los/services/disclosures.py | tests/notices/test_render.py, tests/notices/test_send.py, tests/services/test_disclosures.py |
| N-04 | FCA initial disclosure | done | data/reference/notices.csv, src/los/notices/content.py, src/los/notices/send.py, src/los/services/disclosures.py | tests/api/test_notices_fees.py, tests/notices/test_n04_n11.py, tests/notices/test_send.py, tests/services/test_disclosures.py |
| N-05 | Right to interest-rate review | done | data/reference/notices.csv, src/los/notices/content.py | tests/deadlines/test_conditions.py, tests/notices/test_n04_n11.py, tests/services/test_disclosures.py |
| N-06 | Notice of special flood hazards | done | data/reference/notices.csv, src/los/notices/content.py | tests/acceptance/test_a16_focused_evidence.py, tests/api/test_a04_flood_escrow.py, tests/notices/test_a04_flood_escrow_delivery.py, tests/notices/test_n04_n11.py, tests/services/test_disclosures.py |
| N-07 | Flood escrow notice | done | data/reference/notices.csv, src/los/notices/content.py | tests/acceptance/test_a16_focused_evidence.py, tests/acceptance/test_at_15.py, tests/api/test_a04_flood_escrow.py, tests/notices/test_a04_flood_escrow_delivery.py, tests/notices/test_a15_n07_model_narrative.py, tests/notices/test_n04_n11.py, tests/services/test_disclosures.py |
| N-08 | Loan Estimate, Closing Disclosure | done | data/reference/notices.csv, src/los/calc/closing_cash_comparison.py, src/los/calc/closing_cost_allocations.py, src/los/calc/loan_estimate.py, src/los/notices/closing_disclosure.py, src/los/notices/closing_purchase.py, src/los/notices/closing_purchase_escrow.py, src/los/notices/content.py, src/los/notices/loan_estimate.py, src/los/notices/loan_estimate_escrow.py, src/los/notices/send.py, src/los/operations/closing_disclosure_evidence.py, src/los/operations/loan_estimate.py, src/los/services/disclosures.py | tests/api/test_hmda_closing_disclosure_facts.py, tests/api/test_notices_fees.py, tests/api/test_t08_loan_estimate_evidence.py, tests/api/test_t09_closing_disclosure_evidence.py, tests/demo/test_portfolio.py, tests/notices/test_n04_n11.py, tests/notices/test_send.py, tests/services/test_disclosures.py, tests/services/test_t08_loan_estimate_calculations.py, tests/services/test_t08_loan_estimate_escrow.py, tests/services/test_t08_loan_estimate_interest.py, tests/services/test_t09_closing_cash_comparison.py, tests/services/test_t09_closing_cost_allocations.py, tests/services/test_t09_closing_disclosure_assembly.py, tests/services/test_t09_closing_disclosure_baseline.py, tests/services/test_t09_closing_disclosure_dated_apr.py, tests/services/test_t09_closing_disclosure_prepaid.py, tests/services/test_t09_corrected_closing_disclosure_receipt.py |
| N-09 | Committee decision | done | data/reference/notices.csv, src/los/notices/content.py | tests/notices/test_local_time_notice.py, tests/notices/test_n04_n11.py, tests/notices/test_send.py, tests/services/test_review.py |
| N-10 | Monitoring information request | done | data/reference/notices.csv, src/los/notices/content.py | tests/notices/test_n04_n11.py, tests/services/test_disclosures.py |
| N-11 | Territory notice to other FCS institutions | done | data/reference/notices.csv, src/los/notices/content.py | tests/api/test_notices_fees.py, tests/notices/test_n04_n11.py, tests/services/test_disclosures.py |
| N-R1 | N-01 is generated from the decision record. Reasons print in ranked order and may not be e | done | src/los/notices/render.py | tests/notices/test_n01_n03.py |
| N-R2 | For a covered decision under § 617.7300, send written notice to all primary applicants [V] | done | src/los/notices/send.py | tests/notices/test_send.py |
| N-R3 | Electronic delivery to a consumer requires recorded E-SIGN consent before the first electr | done | src/los/notices/send.py | tests/notices/test_send.py |
| N-14 | Homeownership counseling list | done | data/reference/notices.csv, src/los/operations/notices.py, src/los/operations/respa_counseling.py | tests/api/test_respa_counseling.py, tests/api/test_respa_notice_boundaries.py |
| N-15 | Special information booklet | done | data/reference/notices.csv, src/los/operations/notices.py | tests/api/test_respa_notice_boundaries.py |
| N-16 | Good faith estimate | done | data/reference/notices.csv, src/los/operations/notices.py | tests/api/test_respa_notice_boundaries.py |
| N-17 | HUD-1 settlement statement | done | data/reference/notices.csv, src/los/operations/notices.py | tests/api/test_respa_notice_boundaries.py |
| N-18 | Affiliated-business disclosure | done | data/reference/notices.csv, src/los/operations/notices.py, src/los/operations/respa_referral.py | tests/api/test_respa_notice_boundaries.py, tests/api/test_respa_referral_projection_draft.py |
| N-19 | Initial escrow account statement | done | data/reference/notices.csv, src/los/operations/escrow.py | tests/api/test_t07_escrow.py, tests/deadlines/test_t07_escrow_statement.py |
| N-20 | Military Lending Act disclosures | done | data/reference/notices.csv, src/los/operations/notices.py | tests/api/test_c06_n20_complete_modeled_draft.py |
| RR-1 | Each DOCUMENT and COMMUNICATION carries a retention_class; the disposal date is computed,  | done | src/los/retention.py | tests/services/test_disclosures.py, tests/test_rdd_retention_committee.py, tests/test_retention.py |
| RR-2 | Withdrawn, denied and incomplete applications are retained on the same schedule as origina | done | src/los/retention.py | tests/test_rdd_retention_committee.py, tests/test_retention.py |
| IC-1 | Every decision references a delegation row valid for the approver, exposure, risk rating a | done | src/los/workflow/decision.py | tests/api/test_scorecard.py, tests/controls/test_a16_at33.py, tests/controls/test_ic_1.py, tests/controls/test_ic_1_seed_demo.py, tests/services/test_decision.py, tests/web/test_decision.py, tests/workflow/test_decision.py |
| IC-2 | Incompatible duties are enforced by the system: enter facts versus approve; order valuatio | done | src/los/controls.py, src/los/operations/valuations.py, src/los/services/decision.py, src/los/workflow/decision.py | tests/api/test_determinations.py, tests/api/test_facts.py, tests/api/test_override_transition_race.py, tests/controls/test_ic_2.py, tests/services/test_decision_h05a.py, tests/workflow/test_decision.py, tests/workflow/test_gates_g05_g07.py, tests/workflow/test_joint_intent_offer.py |
| IC-3 | Three-way term reconciliation: approved terms, executed documents, booked loan. Difference | done | src/los/workflow/closing.py, src/los/workflow/gates/g05_g07.py | tests/controls/test_ic_3.py, tests/workflow/test_closing.py, tests/workflow/test_gates_g05_g07.py |
| IC-4 | Every attribute on a regulatory report traces to fact versions through a determination | done | src/los/reports/lineage.py | tests/controls/test_ic_4.py, tests/reports/test_hmda_lineage_locked.py, tests/reports/test_reports.py |
| IC-5 | Interfaces carry record counts and control totals; mismatches hold the batch | done | src/los/reports/interfaces.py | tests/controls/test_ic_5.py, tests/reports/test_reports.py, tests/workflow/test_closing.py |
| IC-6 | Overrides and exceptions are reported to the board at the frequency policy sets (§ 614.415 | done | src/los/reports/board.py | tests/controls/test_ic_6.py, tests/reports/test_reports.py, tests/web/test_new_eyes_repairs.py |
| IC-7 | Parameter changes (Section 1) are dual-approved, effective-dated and logged | done | src/los/params.py | tests/controls/test_ic_7.py, tests/test_a04_flood_escrow_model.py, tests/test_params.py, tests/web/test_new_eyes_repairs.py |
| AT-01 | Consumer rural home loan; five TRID elements on file | done | - | tests/acceptance/test_at_01.py |
| AT-02 | Loan Estimate mailed Thu 2027-03-04 | done | - | tests/acceptance/test_at_02.py |
| AT-03 | Closing Disclosure hand-delivered Tue 2027-03-09 | done | - | tests/acceptance/test_at_03.py |
| AT-04 | Closing Disclosure received; APR later becomes inaccurate under § 1026.22 | done | - | tests/acceptance/test_at_04.py |
| AT-05 | Application complete 2027-03-01 | done | - | tests/acceptance/test_at_05.py |
| AT-06 | Agricultural operating loan to an LLC | done | src/los/notices/send.py | tests/acceptance/test_at_06.py, tests/api/test_notices_fees.py, tests/notices/test_send.py |
| AT-07 | Agricultural real estate loan with a first lien that includes the farmhouse | done | - | tests/acceptance/test_at_07.py |
| AT-08 | First-lien, conforming, principal-dwelling consumer loan; APOR 6.550 on the rate-set date | done | - | tests/acceptance/test_at_08.py |
| AT-09 | HPML purchase; seller acquired 85 days before the consumer's contract for $200,000 | done | - | tests/acceptance/test_at_09.py |
| AT-10 | Individual signer born 1991-06-15 | done | - | tests/acceptance/test_at_10.py |
| AT-11 | Two primary obligors with gross cash farm income of $200,000 and $160,000; guarantor with  | done | - | tests/acceptance/test_at_11.py |
| AT-12 | Lending limit base $200,000,000; borrower total including attributed loans $27,500,000 | done | - | tests/acceptance/test_at_12.py |
| AT-13 | Borrower A owns 30% of voting stock of B and A's employee is B's chief financial officer | done | - | tests/acceptance/test_at_13.py, tests/api/test_relationships.py |
| AT-14 | Real estate transaction value $250,000 | done | - | tests/acceptance/test_at_14.py |
| AT-15 | Building in an SFHA; community participates; loan $400,000; NFIP maximum for the property  | done | - | tests/acceptance/test_at_15.py |
| AT-16 | Denial notice received by applicant 2027-04-05 | done | - | tests/acceptance/test_at_16.py, tests/services/test_decision.py, tests/services/test_review.py |
| AT-17 | Committee meets 2027-06-01 | done | - | tests/acceptance/test_at_17.py, tests/services/test_review.py |
| AT-18 | Construction loan of $450,000 for a commercial facility, made 2026 | done | - | tests/acceptance/test_at_18.py |
| AT-19 | Final action on a reportable application on 2027-02-10 | done | - | tests/acceptance/test_at_19.py |
| AT-20 | A purpose allocation with an existing analysis changes so that consumer use is now primary | done | - | tests/acceptance/test_at_20.py, tests/rules/test_ar01.py |
| AT-21 | TRID loan; Loan Estimate not yet received by the consumer | done | - | tests/acceptance/test_at_21.py |
| AT-22 | An underwriter opens the decision screen | done | - | tests/acceptance/test_at_22.py |
| AT-23 | HPML purchase, known spread, missing seller facts | done | - | tests/rules/test_ar05.py, tests/workflow/test_hpml_closing_evidence.py |
| AT-24 | HPML exempt from § 1026.35(c), or a refinance | done | - | tests/acceptance/test_a16_focused_evidence.py |
| AT-25 | Two applicants, only later statement of intent | done | - | tests/api/test_joint_intent_offer.py |
| AT-26 | Recorded denial in quarter conflicts with inquiry state; another final action has no AR-08 | done | - | tests/api/test_at_26.py |
| AT-27 | Consumer home loan, no business exemption asserted, no repayment source | done | - | tests/acceptance/test_a16_focused_evidence.py |
| AT-28 | Existing purpose analysis followed by allocation edit | done | - | tests/acceptance/test_at_20.py |
| AT-29 | Denied application, no extension, with DL-28 missed before denial and no commitment | done | - | tests/deadlines/test_a16_at29.py |
| AT-30 | Association policy excepted but inadequate; separate required borrower policy | done | - | tests/acceptance/test_a16_focused_evidence.py |
| AT-31 | Current exception under § 614.4935(a)(2) may cease during the loan term | done | - | tests/acceptance/test_a16_focused_evidence.py |
| AT-32 | Consumer rural-home loan to verified non-farmer; another consumer loan to a possible eligi | done | - | tests/rules/test_ar14.py |
| AT-33 | Seeded decision without a decider or matching delegation | done | - | tests/controls/test_a16_at33.py |
| AT-34 | List sent but no receipt; then receipt and selection but no contract | done | - | tests/api/test_a12_review_completion.py |
| AT-35 | Two simultaneous loans with principal weights 1:3 share eligible stock of 1,000 and charge | done | - | tests/web/test_a13_shared_pricing.py |
| AT-36 | A met DL-26 for one structure; a new structure becomes collateral | done | - | tests/api/test_a14_flood_completion.py, tests/api/test_a14_flood_duty_recurrence.py, tests/api/test_a16_flood_structure_creation.py, tests/web/test_a14_flood_duty.py |
| AT-37 | A locked HMDA row was built from identified fact, parameter and determination versions | done | - | tests/acceptance/test_at_37.py |
| AT-38 | Each of DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31 and DL-32 has a matching duty | done | - | tests/api/test_a12_hmda_completion.py, tests/api/test_a12_review_completion.py, tests/api/test_a12_trid_completion.py, tests/api/test_a12_valuation_completion.py, tests/api/test_a16_at38.py |
| AT-39 | Key-factor denial reason, analyst narrative and received credit report | done | - | tests/api/test_at_39.py |
| AT-40 | Securing dwelling on real property with unknown primary agricultural use; FCA agricultural | done | - | tests/acceptance/test_a16_focused_evidence.py |
| AT-41 | Qualifying individual and a required spouse guarantee. Separate examples with an applicant | done | - | tests/api/test_b02_guarantee_signatures.py |
| AT-42 | A guarantees $500,000 of B's $2,000,000 exposure. Separate cases have documented same-term | done | - | tests/api/test_b02_guarantee_lineage.py |
| AT-43 | A previously classified $2 million commercial HVCRE facility, with completion and property | done | - | tests/services/test_b05_hvcre_reclassification.py |
| AT-44 | The same request has an assigned officer and two actual originators. Evidence establishes  | done | - | tests/api/test_b03_organization.py, tests/api/test_b03_originator_recording.py |
| AT-45 | Booked principal of $100,000 and $200,000 in separate documented classes and $50,000 with  | done | - | tests/reports/test_b04_classification_report.py, tests/workflow/test_b04_classification_offer.py |
| AT-46 | A scoped borrower and facility assessment, authority through grade 11, independent UCS evi | done | - | tests/api/test_b06_rating_assessment.py, tests/services/test_b06_rating.py |
| AT-47 | Same consumer purchase with 10 and 30 acres; separate mixed-purpose entity applicant and s | done | - | tests/api/test_c07_at47_purpose_private.py, tests/rules/test_ar20.py |
| AT-48 | First-user title transfer financed by a 12-month construction loan; separate bridge, const | done | - | tests/rules/test_ar20.py |
| AT-49 | Integrated-disclosure loan and separately fully supported §1026.3(h) loan; third loan miss | done | - | tests/api/test_c07_at49_routes_private.py |
| AT-50 | Monday sufficient information, correct recipient/source; Friday case; denial before vs aft | done | - | tests/api/test_respa_counseling.py |
| AT-51 | Two distinct referrals and persons; separate required-use and GFE-alternative evidence | done | - | tests/api/test_respa_referral_projection_draft.py |
| AT-52 | $2,400 tax and $1,200 insurance annual disbursements, conditional escrow established at se | done | src/los/operations/escrow.py | tests/api/test_t07_escrow.py, tests/calc/test_t07_escrow.py, tests/deadlines/test_t07_escrow_statement.py, tests/deadlines/test_t07_escrow_timing.py |
| AT-53 | Same collateral in two requests, one missing an actual lien or lender source; separate ass | done | - | tests/rules/test_ar20.py |
| AT-54 | Two consumers, one covered; unknown and later status change | done | - | tests/api/test_c05_mla_spouse_private.py |
| AT-55 | Qualifying check 30 vs 31 days before application; firm offer response 60 vs 61 days; late | done | - | tests/rules/test_mla_check_timing_draft.py |
| AT-56 | Purchased car secured by itself, different car, and unrelated cash-out; secured cooperativ | done | - | tests/api/test_c07_at56_cooperative_private.py, tests/api/test_mla_cashout_scope.py, tests/api/test_mla_vehicle_draft.py |
| AT-57 | Supported closed-end MAPR 36.000 vs 36.001 percent; unrounded 36.0004 displayed as 36.000 | done | - | tests/calc/test_c06_mapr_draft.py |
| AT-58 | Arbitration, prepayment and account access; qualifying direct debit versus unauthorized ac | done | - | tests/test_c06_acceptance_trace_draft.py |
| AT-59 | Written and oral before/equal/after obligation; compliant toll-free number, no call, disti | done | - | tests/test_c06_acceptance_trace_draft.py |
| AT-60 | No-balance open-end cycle and participation fees $100/$100.01 annually | done | - | tests/test_c06_acceptance_trace_draft.py |
| AT-61 | Zero-tolerance excesses $30, $25, $25, $15; group baseline $1,000 and actual $1,190 | done | - | tests/api/test_a12_trid_completion.py, tests/calc/test_t04_tolerance.py |
| AT-62 | Group baseline $1,000 includes $100 for a service not obtained; actual $1,000 | done | - | tests/calc/test_t04_tolerance.py |
| AT-63 | Two qualifying changed circumstances increase the group by 5% then 6%; separate unrelated  | done | - | tests/calc/test_t04_tolerance.py |
| AT-64 | Principal and interest $2,000.49; mortgage insurance $164.49; no escrow | done | - | tests/calc/test_t06_loan_calculations.py |
| AT-65 | Non-rounded estimate $12,500.35; final $12,500.35, then $12,500.36 | done | - | tests/services/test_t09_closing_cash_comparison.py |
| AT-66 | $5,000 advance, 24 monthly payments total: 23 of $230 and a final payment of $280 | done | - | tests/calc/test_t05_appendix_j.py |
| AT-67 | Advances of $20,000 on 1979-04-10, 1979-06-12 and 1979-09-18; 240 monthly payments of $612 | done | - | tests/calc/test_t05_appendix_j.py |
| AT-68 | 30-year $100,000 loan with no prepaid finance charge, 9% for year one, annual adjustments  | done | - | tests/calc/test_t06_loan_calculations.py |
| AT-69 | Appendix E schedule: $1,560 annual disbursements, $130 monthly, lowest trial balance -$780 | done | - | tests/calc/test_t07_escrow.py |
| AT-70 | A fee change makes the disclosed APR inaccurate under § 1026.22; separate mortgage case re | done | - | tests/services/test_t09_corrected_closing_disclosure_end_to_end.py |
| AT-71 | Written list applies; application on Monday, offices open Monday to Friday | done | - | tests/api/test_t03_provider_list.py |
| AT-72 | Principal $2,500 and $40 prepaid finance charge paid at closing; separate $2,540 note incl | done | - | tests/calc/test_t06_loan_calculations.py |
| AT-73 | Purchase: price $300,000, loan $240,000, borrower closing costs $9,950 including $450 paid | done | - | tests/services/test_t09_closing_cash_comparison.py |
| AT-74 | Refinance: loan $200,000, costs $6,000 including $400 paid before closing, payoffs $180,00 | done | - | tests/services/test_t09_closing_cash_comparison.py |
| AT-75 | Regular loan with disclosed APR 7.00%; actual APR 7.125%, then 7.15%; separate mortgage ca | done | - | tests/services/test_t09_corrected_wait.py |
| AT-76 | Estimated lender credits $750; actual credits $500. Separate case: $750 credit for an appr | done | - | tests/calc/test_t04_tolerance.py |
| AT-77 | Shopping permitted for unaffiliated required service; consumer chooses a provider off the  | done | - | tests/workflow/test_t03_fee_model.py |
| AT-78 | Recording fee $100 paid at consummation; actual recording fee $70 and $30 refunded after r | done | - | tests/calc/test_t04_tolerance.py |
| AT-79 | Affiliate appraisal estimated $200; qualifying changed circumstance increases it to $400,  | done | - | tests/calc/test_t04_tolerance.py |
| AT-80 | Group title fee estimated $400, actual $500; a changed circumstance raises the whole group | done | - | tests/calc/test_t04_tolerance.py |
| AT-81 | Fixed $180,000, 30 years, 6.5%; annual tax $2,400 and insurance $1,200; monthly car $350,  | done | - | tests/rules/test_ar22.py |
| AT-82 | $200,000, 30 years, 6% for five years, then index 4.5% plus 3% | done | - | tests/rules/test_ar22.py |
| AT-83 | 2026 note $137,958, total loan amount $135,000, fees $4,100 | done | - | tests/rules/test_ar22.py |
| AT-84 | Note $140,000; applicable year established as 2027 | done | - | tests/rules/test_ar22.py |
| AT-85 | First-lien portfolio QM, APOR 6.50%, APR 9.99% then 10.00% | done | - | tests/rules/test_ar22.py |
| AT-86 | Creditor assets $2.6 billion on 2024-12-31 and $2.9 billion on 2025-12-31; 2026 consummati | done | - | tests/rules/test_ar22.py |
| AT-87 | 2,000 then 2,001 qualifying transferred or committed first liens in applicable year | done | - | tests/rules/test_ar22.py |
| AT-88 | Balloon, 31-year or interest-only portfolio loan | done | - | tests/rules/test_ar22.py |
| AT-89 | Withdrawal before credit decision after DTI calculation | done | - | tests/api/test_t11_dti_reliance.py |
| AT-90 | ATR-exempt transaction without an independently supported QM finding | done | - | tests/rules/test_ar05.py |
| AT-91 | Employment income relied on, oral verification documented; application debt absent from re | done | - | tests/api/test_t12_atr.py |
| AT-92 | $200,000 over 30 years. Initial rate 5% for three years. Annual adjustment cap: two percen | done | - | tests/rules/test_ar22.py |
| AT-93 | An otherwise eligible loan has a forward acquisition commitment at consummation to an inve | done | - | tests/rules/test_ar22.py |
| AT-94 | A construction phase starts with a 12-month term, renewable for another 12 months. A separ | done | - | tests/rules/test_ar22.py |
