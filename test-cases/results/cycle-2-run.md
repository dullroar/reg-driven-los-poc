# System test results (generated)

API calls: 708. Cases: 23. Passed: 23.

| Case | Title | Result | Checks | Failed |
| --- | --- | --- | --- | --- |
| HP-01 | Consumer rural home purchase, two applicants, from application to booked loan | pass | 98 | 0 |
| HP-02 | Agricultural operating loan to a family LLC, with owner guarantors, to booked loan | pass | 65 | 0 |
| HP-03 | Farm real estate purchase with the farmhouse: appraisal copy rule, no monitoring request (AT-07) | pass | 25 | 0 |
| HP-04 | Denied operating loan: adverse action notice controls and a timely credit review (AT-16, AT-17) | pass | 38 | 0 |
| HP-05 | HMDA register: compliance builds and locks 2027Q1 and finds the booked HP-01 loan (AT-19) | pass | 6 | 0 |
| EC-01 | Rural home eligibility at the population line: 2,500 eligible, 2,501 not (AR-10) | pass | 39 | 0 |
| EC-02 | HPML at the line: APOR 6.550, APR 8.050 is HPML, 8.049 is not (AT-08) | pass | 38 | 0 |
| EC-03 | Young farmer on the 36th birthday: young the day before, not young on the day (AT-10) | pass | 22 | 0 |
| EC-04 | Lending limit: 27.5M exposure plus 3.0M is blocked, plus 2.5M passes (AT-12) | pass | 26 | 0 |
| EC-05 | Valuation type for a cash-rented farm at 250,000.00 / .01 / 1,000,000.01, and the business-loan exemption (AT-14) | pass | 49 | 0 |
| EC-06 | Credit review request on day 31 is out of time: logged, no committee (AT-16) | pass | 32 | 0 |
| EC-14 | Deadlines around Independence Day 2027 (Sun 07-04, observed Mon 07-05) on both calendars | pass | 33 | 0 |
| EC-07 | Fees before the Loan Estimate: appraisal fee blocked by G-01, credit report fee allowed (AT-21) | pass | 32 | 0 |
| EC-08 | Monitoring information: hidden from the underwriter, the attempt is logged (AT-22) | pass | 34 | 0 |
| EC-09 | Bad input is refused with the documented error, and nothing is half-written | pass | 18 | 0 |
| EC-10 | Acts out of order are refused by the workflow | pass | 22 | 0 |
| EC-11 | Separation of duties: self-approval of overrides and parameters is refused | pass | 37 | 0 |
| EC-12 | Territory: an applicant wholly outside the chartered territory (Johnson County) | pass | 25 | 0 |
| EC-13 | Flood: home in zone AE, 400,000 loan, designated; G-05 blocked until the policy and N-06 (AT-15) | pass | 54 | 0 |
| EC-15 | A purpose edit that makes consumer use primary makes Regulation Z apply (AT-20) | pass | 32 | 0 |
| EC-16 | Incomplete application: notice of incompleteness and the daily job | pass | 23 | 0 |
| EC-17 | Counteroffer not accepted by the expiry date is closed by the daily job | pass | 27 | 0 |
| EC-19 | Names with diacritics, an apostrophe and a hyphen survive storage and search | pass | 36 | 0 |

## HP-01: Consumer rural home purchase, two applicants, from application to booked loan

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Marcus J. Lindqvist (HTTP 200)
- [x] add address to party d999b30334964996aa15f7d7b4adfa92 (HTTP 200)
- [x] record facts on party d999b30334964996aa15f7d7b4adfa92 (HTTP 200)
- [x] add financial_statement to party d999b30334964996aa15f7d7b4adfa92 (HTTP 200)
- [x] record facts on financial_statement a47bfd71234f4105ad3b67e2ff75094b (HTTP 200)
- [x] add income_line to financial_statement a47bfd71234f4105ad3b67e2ff75094b (HTTP 200)
- [x] add co_applicant Danielle R. Lindqvist (HTTP 200)
- [x] add address to party 84dcc5725a3a418e84882d6d37959ef1 (HTTP 200)
- [x] record facts on party 84dcc5725a3a418e84882d6d37959ef1 (HTTP 200)
- [x] add financial_statement to party 84dcc5725a3a418e84882d6d37959ef1 (HTTP 200)
- [x] record facts on financial_statement e3ec5cec81384e79b72d6b30f4372142 (HTTP 200)
- [x] add income_line to financial_statement e3ec5cec81384e79b72d6b30f4372142 (HTTP 200)
- [x] record facts on application eadcbfa2e8714bb98b121902324ecb50 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 0a36270584534116b2c845aa74c8a371 (HTTP 200)
- [x] record facts on collateral 0a36270584534116b2c845aa74c8a371 (HTTP 200)
- [x] record facts on collateral 0a36270584534116b2c845aa74c8a371 (HTTP 200)
- [x] record facts on purpose_allocation 0179276c901f4c368fce6d5eae3a8d8b (HTTP 200)
- [x] record facts on credit_request 005288295fb347b09e44ed9f433f8fbb (HTTP 200)
- [x] add repayment_source to credit_request 005288295fb347b09e44ed9f433f8fbb (HTTP 200)
- [x] add structure to collateral 0a36270584534116b2c845aa74c8a371 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 0a36270584534116b2c845aa74c8a371 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record the monitoring information the applicant gave (HTTP 200)
- [x] record the monitoring information the applicant gave (HTTP 200)
- [x] the APR with no finance charge is the note rate
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-01 says consumer purpose
- [x] AR-03 says Regulation Z covers the loan
- [x] AR-05 says not HPML (APR under APOR 6.550)
- [x] AR-12 says Story County is in the territory
- [x] read the deadlines (HTTP 200)
- [x] DL-01 (Loan Estimate) is due Thu 2027-03-04
- [x] rely on the appraisal (HTTP 200)
- [x] send the appraisal copy N-03 (HTTP 200)
- [x] send the Loan Estimate (HTTP 200)
- [x] the Loan Estimate is stored as a communication
- [x] record the receipt of the Loan Estimate (HTTP 200)
- [x] record the intent to proceed (HTTP 200)
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] gate G-03 (decision) passes
- [x] record the underwriting standards (HTTP 200)
- [x] approve the credit (HTTP 200)
- [x] the status is approved
- [x] the applicants accept the commitment (HTTP 200)
- [x] record the executed terms (HTTP 200)
- [x] send the Closing Disclosure (HTTP 200)
- [x] record the receipt of the Closing Disclosure (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] ask to override AR-14 (HTTP 200)
- [x] approve the override of AR-14 (HTTP 200)
- [x] read deadlines (HTTP 200)
- [x] set the clock to 2027-03-09T09:00:00-06:00 (HTTP 200)
- [x] send N-05 (HTTP 200)
- [x] record the flood review (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] record facts on application eadcbfa2e8714bb98b121902324ecb50 (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] consummate (HTTP 200)
- [x] the status is consummated
- [x] authorize the disbursement (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] record facts on collateral_link cc4bd03015bc45919cfbaaab4955edb2 (HTTP 200)
- [x] add insurance_policy to collateral 0a36270584534116b2c845aa74c8a371 (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] release the funds (HTTP 200)
- [x] the status is funded
- [x] book the loan (HTTP 200)
- [x] the status is booked
- [x] read the origination snapshot (HTTP 200)
- [x] the snapshot holds the booked rate
- [x] read events (HTTP 200)
- [x] the event log holds EV-01
- [x] the event log holds EV-03
- [x] the event log holds EV-05
- [x] the event log holds EV-06
- [x] the event log holds EV-04
- [x] the event log holds EV-10
- [x] the event log holds EV-14
- [x] the event log holds EV-16
- [x] the event log holds EV-17
- [x] the event log holds EV-18
- Note: Determinations after the six TRID elements: {'AR-01': 'consumer', 'AR-02': 'dwelling', 'AR-03': 'covered', 'AR-04': 'covered', 'AR-05': 'not_hpml', 'AR-06': 'regime_a', 'AR-07': 'applies', 'AR-08': 'reportable', 'AR-09': 'not_required', 'AR-10': 'rural_home', 'AR-11': 'not_applicable', 'AR-12': 'in_territory', 'AR-13': 'appraisal_licensed_or_certified', 'AR-14': 'indeterminate', 'AR-15': 'within_limit', 'AR-16': 'not_in_sfha', 'AR-17': 'not_required', 'AR-18': 'not_applicable', 'AR-19': 'not_hvcre'}
- Note: G-05 blockers cleared, in order: ['G05_INDETERMINATE_DETERMINATION', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-25_NOT_MET', 'DL-26_NOT_MET', 'G05_JOINT_INTENT_EVIDENCE_MISSING']

## HP-02: Agricultural operating loan to a family LLC, with owner guarantors, to booked loan

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Hartwig Prairie Grain, LLC (HTTP 200)
- [x] add address to party 1c47e15e31374e3fabc3b463a40cd9ae (HTTP 200)
- [x] record facts on party 1c47e15e31374e3fabc3b463a40cd9ae (HTTP 200)
- [x] add financial_statement to party 1c47e15e31374e3fabc3b463a40cd9ae (HTTP 200)
- [x] add income_line to financial_statement 60d2ebdcd05347938170a22c54efb225 (HTTP 200)
- [x] add income_line to financial_statement 60d2ebdcd05347938170a22c54efb225 (HTTP 200)
- [x] record facts on application 1389ed55c66e4191a3d99755280fb862 (HTTP 200)
- [x] add guarantor Karl D. Hartwig (HTTP 200)
- [x] record facts on party 4618f9e9bc6f4973a66fc9725cf82737 (HTTP 200)
- [x] the officer can record that the owner owns the entity (party_relationship)
- [x] add guarantor Brenda K. Hartwig (HTTP 200)
- [x] record facts on party 997099367c454290a0c98d04d65998b3 (HTTP 200)
- [x] the officer can record that the owner owns the entity (party_relationship)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 73fa9c64308c4e36b7ac6ee5ab3a24bf (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 73fa9c64308c4e36b7ac6ee5ab3a24bf (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-01 says agricultural purpose
- [x] AR-03 says Regulation Z does not apply
- [x] AR-09 says the EIR disclosure is required
- [x] AR-10 says eligible as a farmer
- [x] AR-15 says within the lending limit
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] read the AR-14 determination (HTTP 200)
- [x] AR-14 reads both owners of the LLC
- [x] read the deadlines (HTTP 200)
- [x] no Loan Estimate deadline (DL-01) exists
- [x] list tasks (HTTP 200)
- [x] a Loan Estimate can not be sent for an exempt loan
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] gate G-03 (decision) passes
- [x] record the underwriting standards (HTTP 200)
- [x] approve the credit (HTTP 200)
- [x] the borrower accepts the commitment (HTTP 200)
- [x] record the executed terms (HTTP 200)
- [x] read the closing gate (HTTP 200)
- [x] G-05 needs the EIR disclosure N-04 (DL-24)
- [x] send the EIR disclosure N-04 (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] send N-05 (HTTP 200)
- [x] read the application (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] record facts on application_party 66b3ed34e02a41af9b2e2b5b0c492945 (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] consummate (HTTP 200)
- [x] the status is consummated
- [x] authorize the disbursement (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] record facts on collateral_link b18364997e9640a397310028d05710ce (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] release the funds (HTTP 200)
- [x] the status is funded
- [x] book the loan (HTTP 200)
- [x] the status is booked
- Note: Determinations: {'AR-01': 'agricultural', 'AR-02': 'not_a_dwelling', 'AR-03': 'exempt_business_or_agricultural_purpose', 'AR-04': 'not_covered', 'AR-05': 'not_applicable', 'AR-06': 'regime_c', 'AR-07': 'does_not_apply', 'AR-08': 'excluded', 'AR-09': 'required', 'AR-10': 'farmer_rancher_aquatic', 'AR-11': 'full_time', 'AR-12': 'in_territory', 'AR-13': 'not_real_estate', 'AR-14': 'not_ybs', 'AR-15': 'within_limit', 'AR-16': 'no_structure', 'AR-17': 'not_required', 'AR-18': 'not_applicable', 'AR-19': 'not_hvcre'}
- Note: Tasks: []
- Note: G-05 blockers before the disclosures: ['DL-24_NOT_MET', 'DL-25_NOT_MET', 'G05_SIGNING_AUTHORITY_MISSING']
- Note: G-05 blockers cleared after N-04: ['DL-25_NOT_MET', 'G05_SIGNING_AUTHORITY_MISSING']

## HP-03: Farm real estate purchase with the farmhouse: appraisal copy rule, no monitoring request (AT-07)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Gerald W. Vander Ploeg (HTTP 200)
- [x] add address to party fb03b329f0794e09bf3ddaedf3d95be6 (HTTP 200)
- [x] record facts on party fb03b329f0794e09bf3ddaedf3d95be6 (HTTP 200)
- [x] add financial_statement to party fb03b329f0794e09bf3ddaedf3d95be6 (HTTP 200)
- [x] add income_line to financial_statement 3c43b4c999c543b7aa730d8cca8a6c5f (HTTP 200)
- [x] record facts on application d838529b74194fddb66be16e169bf674 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request bb76b412b09c45a6a367be812b9b6934 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request bb76b412b09c45a6a367be812b9b6934 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] record facts on credit_request bb76b412b09c45a6a367be812b9b6934 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-02: the farmhouse is a dwelling
- [x] AR-07: the appraisal-copy rule applies
- [x] AR-03: Regulation Z does not apply
- [x] read the deadlines (HTTP 200)
- [x] N-03 notice (DL-13) is due on the third business day, Thu 2027-03-04
- [x] ask whether to request monitoring information (HTTP 200)
- [x] monitoring information is not requested (not a principal-dwelling purchase)
- Note: Determinations: {'AR-01': 'agricultural', 'AR-02': 'dwelling', 'AR-03': 'exempt_business_or_agricultural_purpose', 'AR-04': 'not_covered', 'AR-05': 'not_applicable', 'AR-06': 'indeterminate', 'AR-07': 'applies', 'AR-08': 'excluded', 'AR-09': 'required', 'AR-10': 'farmer_rancher_aquatic', 'AR-11': 'full_time', 'AR-12': 'in_territory', 'AR-13': 'valuation', 'AR-14': 'not_ybs', 'AR-15': 'within_limit', 'AR-16': 'determination_required', 'AR-17': 'not_required', 'AR-18': 'not_applicable', 'AR-19': 'not_hvcre'}

## HP-04: Denied operating loan: adverse action notice controls and a timely credit review (AT-16, AT-17)

- [x] set the clock to 2027-03-22T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Dale A. Reinholt (HTTP 200)
- [x] add address to party ce113be40d944446911ca80ff09629ef (HTTP 200)
- [x] record facts on party ce113be40d944446911ca80ff09629ef (HTTP 200)
- [x] add financial_statement to party ce113be40d944446911ca80ff09629ef (HTTP 200)
- [x] add income_line to financial_statement b59a00826c7546e49a9cb7cb19a2b9a5 (HTTP 200)
- [x] record facts on application 1d8fbd0db2714c12bbd0e4fbc35b8812 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request fc2b92f7f3d54c0e91fdd893aa0f5efe (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request fc2b92f7f3d54c0e91fdd893aa0f5efe (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] set the clock to 2027-04-01T09:00:00-06:00 (HTTP 200)
- [x] record the standards (coverage not met) (HTTP 200)
- [x] a denial for an unmet standard needs no exception (spec 7.3, G-03 for a denial)
- [x] the status is denied
- [x] read the decision (HTTP 200)
- [x] the reasons are kept in rank order
- [x] N-01 is refused before a second user confirms the reasons (G-04)
- [x] the approver who denied can not confirm the reasons (HTTP 403 control)
- [x] a second user confirms the reasons (HTTP 200)
- [x] record receipt of the notice on 2027-04-05 (HTTP 200)
- [x] set the clock to 2027-05-05T09:00:00-06:00 (HTTP 200)
- [x] the written review request arrives 2027-05-05 (HTTP 200)
- [x] a request on day 30 is timely
- [x] the status is under_review
- [x] a meeting with less than the notice period is refused (DL-20) (HTTP 403 control)
- [x] schedule the committee for 2027-06-01 (HTTP 200)
- [x] read deadlines (HTTP 200)
- [x] the meeting notice is due by 2027-05-17 (AT-17)
- [x] the committee decision is due by 2027-07-01 (AT-17)
- Note: N-01 after confirmation: HTTP 200 
- Note: Review deadlines: {'DL-24': None, 'DL-25': None, 'DL-20': '2027-05-17', 'DL-21': '2027-07-01'}

## HP-05: HMDA register: compliance builds and locks 2027Q1 and finds the booked HP-01 loan (AT-19)

- [x] a loan officer can not read the register (HTTP 403 role)
- [x] build the 2027Q1 register (HTTP 200)
- [x] read the 2027Q1 register (HTTP 200)
- [x] the register holds the Lindqvist loan of 285,000 (HP-01)
- [x] the register leaves out the agricultural LLC loan (HP-02)
- [x] the HP-01 row is valid: no lock blocker names it
- Note: Build answer: {'quarter': '2027Q1', 'row_count': 1}
- Note: Lock refused: [{'code': 'AR-08_MISSING', 'text': "The determination AR-08 of 's09-cr-1' is not on file.", 'spec_id': 'AR-08'}]

## EC-01: Rural home eligibility at the population line: 2,500 eligible, 2,501 not (AR-10)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Jessica M. Halvorson (HTTP 200)
- [x] add address to party db5a458b13544a3cb642ea3821d226b8 (HTTP 200)
- [x] record facts on party db5a458b13544a3cb642ea3821d226b8 (HTTP 200)
- [x] add financial_statement to party db5a458b13544a3cb642ea3821d226b8 (HTTP 200)
- [x] record facts on financial_statement 8bacb8a11ddb465cbd713a650e591366 (HTTP 200)
- [x] add income_line to financial_statement 8bacb8a11ddb465cbd713a650e591366 (HTTP 200)
- [x] record facts on application 2c69f81bdada48efa5882535b57f6f42 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] record facts on collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] record facts on collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] record facts on purpose_allocation fd77e80842e24b7fb529070907f2c688 (HTTP 200)
- [x] record facts on credit_request a240b23451e2404896bd7f5151e319a4 (HTTP 200)
- [x] add repayment_source to credit_request a240b23451e2404896bd7f5151e319a4 (HTTP 200)
- [x] add structure to collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record facts on collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] population 2500 gives AR-10 rural_home
- [x] record facts on collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] population 2501 gives AR-10 ineligible
- [x] record facts on collateral a364dd0b82344cec9ae950429abbc20a (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] population 1639 gives AR-10 rural_home

## EC-02: HPML at the line: APOR 6.550, APR 8.050 is HPML, 8.049 is not (AT-08)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Luis A. Castañeda (HTTP 200)
- [x] add address to party 03f958dc443b4ee1bee07de289e81601 (HTTP 200)
- [x] record facts on party 03f958dc443b4ee1bee07de289e81601 (HTTP 200)
- [x] add financial_statement to party 03f958dc443b4ee1bee07de289e81601 (HTTP 200)
- [x] record facts on financial_statement 845de7db299a4443afcc3c5ba2bac4f0 (HTTP 200)
- [x] add income_line to financial_statement 845de7db299a4443afcc3c5ba2bac4f0 (HTTP 200)
- [x] record facts on application 1a6db29e6c534d6e811c84c93080d724 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 46d9413072c94a7e81cf5a056b790a4d (HTTP 200)
- [x] record facts on collateral 46d9413072c94a7e81cf5a056b790a4d (HTTP 200)
- [x] record facts on collateral 46d9413072c94a7e81cf5a056b790a4d (HTTP 200)
- [x] record facts on purpose_allocation 5ed1804dc9c842deafcded55cecde08b (HTTP 200)
- [x] record facts on credit_request 534b546288e94b3c83e94b8ab161c475 (HTTP 200)
- [x] add repayment_source to credit_request 534b546288e94b3c83e94b8ab161c475 (HTTP 200)
- [x] add structure to collateral 46d9413072c94a7e81cf5a056b790a4d (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 46d9413072c94a7e81cf5a056b790a4d (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record facts on collateral 46d9413072c94a7e81cf5a056b790a4d (HTTP 200)
- [x] the APOR for 2027-03-01, 30-year fixed, is 6.550
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] APR 8.050 gives HPML
- [x] reprice at 8.049 (HTTP 200)
- [x] the APR is 8.049
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] APR 8.049 gives not HPML
- [x] a rate sent as a JSON number with a fraction is refused (HTTP 400 bad_request)

## EC-03: Young farmer on the 36th birthday: young the day before, not young on the day (AT-10)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Cody J. Brandt (HTTP 200)
- [x] add address to party ddb80f3d42f14c4697683d428984ab2a (HTTP 200)
- [x] record facts on party ddb80f3d42f14c4697683d428984ab2a (HTTP 200)
- [x] add financial_statement to party ddb80f3d42f14c4697683d428984ab2a (HTTP 200)
- [x] add income_line to financial_statement fc529c25d5804933b23c55c6ad51bbd2 (HTTP 200)
- [x] record facts on application ce6957d55e514fab8b230df97d0439b0 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 1a44b40de3f844f097a14eb0d0d1a3d7 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 1a44b40de3f844f097a14eb0d0d1a3d7 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] closing 2027-06-14 (age 35): YBS
- [x] record facts on credit_request 1a44b40de3f844f097a14eb0d0d1a3d7 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] closing 2027-06-15 (age 36): not YBS
- Note: AR-14 details on 2027-06-15: On 2027-06-15 the loan is young: no, beginning: no, small: no (gross cash farm income 412000.00 against the limit 350000.00). The loan is not a YBS loan.

## EC-04: Lending limit: 27.5M exposure plus 3.0M is blocked, plus 2.5M passes (AT-12)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Twin Rivers Agri-Holdings, Inc. (HTTP 200)
- [x] add address to party 9403776c0d9941c4963a9af1eeb81c97 (HTTP 200)
- [x] record facts on party 9403776c0d9941c4963a9af1eeb81c97 (HTTP 200)
- [x] add financial_statement to party 9403776c0d9941c4963a9af1eeb81c97 (HTTP 200)
- [x] add income_line to financial_statement 53eaef1640ea48048a2f7e73f41d624e (HTTP 200)
- [x] record facts on application 7e2c0e452a824e90b774ff6b6910a8ef (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request c2f54a21917e45c3b5d7df0a0c98bbbd (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request c2f54a21917e45c3b5d7df0a0c98bbbd (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] 3,000,000 more gives 30,500,000: over the 30,000,000 limit
- [x] mark the application complete (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] G-03 blocks the decision on AR-15
- [x] record facts on credit_request c2f54a21917e45c3b5d7df0a0c98bbbd (HTTP 200)
- [x] record facts on purpose_allocation 40bc36b66f81446baa907d2872cb3f37 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] 2,500,000 gives 30,000,000: at the limit, passes
- [x] an underwriter (authority 1,000,000) can not approve 2,500,000 (HTTP 403 )

## EC-05: Valuation type for a cash-rented farm at 250,000.00 / .01 / 1,000,000.01, and the business-loan exemption (AT-14)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Marilyn J. Eckhoff (HTTP 200)
- [x] add address to party 8afb94c1cd2a40cc9c31d01a25481624 (HTTP 200)
- [x] record facts on party 8afb94c1cd2a40cc9c31d01a25481624 (HTTP 200)
- [x] add financial_statement to party 8afb94c1cd2a40cc9c31d01a25481624 (HTTP 200)
- [x] add income_line to financial_statement 24c9568616eb4732a5d2717195a92b3e (HTTP 200)
- [x] record facts on application af9cbbe9153149b99d699b1ebb71ef07 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 8fee8234fdfa46af8f024f21c7cd32a9 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 8fee8234fdfa46af8f024f21c7cd32a9 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] record facts on credit_request 8fee8234fdfa46af8f024f21c7cd32a9 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 250000.00 gives valuation
- [x] record facts on credit_request 8fee8234fdfa46af8f024f21c7cd32a9 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 250000.01 gives appraisal_licensed_or_certified
- [x] record facts on credit_request 8fee8234fdfa46af8f024f21c7cd32a9 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 1000000.00 gives appraisal_licensed_or_certified
- [x] record facts on credit_request 8fee8234fdfa46af8f024f21c7cd32a9 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 1000000.01 gives appraisal_certified
- [x] take the application (HTTP 200)
- [x] add applicant Gerald W. Vander Ploeg (HTTP 200)
- [x] add address to party 8e1df7e168234caaa9ab024ec812092e (HTTP 200)
- [x] record facts on party 8e1df7e168234caaa9ab024ec812092e (HTTP 200)
- [x] add financial_statement to party 8e1df7e168234caaa9ab024ec812092e (HTTP 200)
- [x] add income_line to financial_statement 4b92648cdd7644e49949c6eff118f3a5 (HTTP 200)
- [x] record facts on application 9b0752503d7943f48adeb9cbfbb1ce6f (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request b3d38e86c7114d4ab253de67749b1f1c (HTTP 200)
- [x] record facts on credit_request b3d38e86c7114d4ab253de67749b1f1c (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request b3d38e86c7114d4ab253de67749b1f1c (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] 600,000 farm purchase repaid from crop income (not rent): exempt, a valuation is enough

## EC-06: Credit review request on day 31 is out of time: logged, no committee (AT-16)

- [x] set the clock to 2027-03-22T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Shawna L. Petersen (HTTP 200)
- [x] add address to party 238c053ef0e44fa697b3e0e114e3301f (HTTP 200)
- [x] record facts on party 238c053ef0e44fa697b3e0e114e3301f (HTTP 200)
- [x] add financial_statement to party 238c053ef0e44fa697b3e0e114e3301f (HTTP 200)
- [x] add income_line to financial_statement eda39b56fb4647de81340700f2a524e7 (HTTP 200)
- [x] record facts on application 1c518367d785490587d6794e9cd82375 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 7c9ba38a84cc4787b466cd3c1b752da8 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 7c9ba38a84cc4787b466cd3c1b752da8 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] set the clock to 2027-04-01T09:00:00-06:00 (HTTP 200)
- [x] record the standards (coverage not met) (HTTP 200)
- [x] a denial for an unmet standard needs no exception (spec 7.3, G-03 for a denial)
- [x] a second user confirms the reasons (HTTP 200)
- [x] send N-01 by mail (HTTP 200)
- [x] record receipt 2027-04-05 (HTTP 200)
- [x] set the clock to 2027-05-06T09:00:00-06:00 (HTTP 200)
- [x] a request arrives 2027-05-06 (HTTP 200)
- [x] the request is not timely
- [x] the status stays denied
- [x] list tasks (HTTP 200)
- [x] no committee task exists
- [x] events (HTTP 200)
- Note: Events after the late request: ['review_request_out_of_time', 'EV-11', 'notice_received:N-01', 'EV-11', 'state_changed', 'EV-10']

## EC-14: Deadlines around Independence Day 2027 (Sun 07-04, observed Mon 07-05) on both calendars

- [x] set the clock to 2027-07-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Rachel S. Kim-Delgado (HTTP 200)
- [x] add address to party 0a2ba2f11b4f4e19962d178920f2db44 (HTTP 200)
- [x] record facts on party 0a2ba2f11b4f4e19962d178920f2db44 (HTTP 200)
- [x] add financial_statement to party 0a2ba2f11b4f4e19962d178920f2db44 (HTTP 200)
- [x] record facts on financial_statement 6ee821dfaaf34bf9947b0babd40905ce (HTTP 200)
- [x] add income_line to financial_statement 6ee821dfaaf34bf9947b0babd40905ce (HTTP 200)
- [x] record facts on application 6b78c998e6c34fbeb1a7e809fcf9e6ec (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 3b59f91375b4439a96bd6ba7bc5c00e4 (HTTP 200)
- [x] record facts on collateral 3b59f91375b4439a96bd6ba7bc5c00e4 (HTTP 200)
- [x] record facts on collateral 3b59f91375b4439a96bd6ba7bc5c00e4 (HTTP 200)
- [x] record facts on purpose_allocation b265d475e8014c50a220cba068f76114 (HTTP 200)
- [x] record facts on credit_request 70061a5a08f44113aaf193ebe50eb6e5 (HTTP 200)
- [x] add repayment_source to credit_request 70061a5a08f44113aaf193ebe50eb6e5 (HTTP 200)
- [x] add structure to collateral 3b59f91375b4439a96bd6ba7bc5c00e4 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 3b59f91375b4439a96bd6ba7bc5c00e4 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] read the deadlines (HTTP 200)
- [x] DL-01 counts BD-G and skips the observed holiday: due Wed 2027-07-07
- [x] mail the Loan Estimate on 2027-07-01 (HTTP 200)
- [x] read the deadlines (HTTP 200)
- [x] DL-02 counts BD-P (Saturday and observed Monday count): earliest Fri 2027-07-09
- [x] presumed receipt of the mailed LE is Mon 2027-07-05 (3 BD-P)
- Note: Earliest consummation after mailing: {'date': '2027-07-09', 'rows': [{'deadline_id': 728, 'deadline_rule_id': 'DL-02', 'title': 'Earliest consummation after Loan Estimate', 'due_at': '2027-07-09', 'status': 'open', 'class': 'M', 'method': 'not_before', 'trigger_event_id': 333, 'trigger_event': 'EV-05', 'satisfied_by_event_id': None, 'subject_id': '6b78c998e6c34fbeb1a7e809fcf9e6ec', 'calendar': 'BD-P', 'citation': '§ 1026.19(e)(1)(iii)(B)', 'note': ''}]}

## EC-07: Fees before the Loan Estimate: appraisal fee blocked by G-01, credit report fee allowed (AT-21)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Jessica M. Halvorson (HTTP 200)
- [x] add address to party 15bfc104112646e78ceeb892bc9e60b5 (HTTP 200)
- [x] record facts on party 15bfc104112646e78ceeb892bc9e60b5 (HTTP 200)
- [x] add financial_statement to party 15bfc104112646e78ceeb892bc9e60b5 (HTTP 200)
- [x] record facts on financial_statement d6476c1c2a2d4016884d3bc3d7c6e1cc (HTTP 200)
- [x] add income_line to financial_statement d6476c1c2a2d4016884d3bc3d7c6e1cc (HTTP 200)
- [x] record facts on application 0b9301e78bca42ee983e11c49f2e8840 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral a4523ec930b347d6a69a00a3fe707e49 (HTTP 200)
- [x] record facts on collateral a4523ec930b347d6a69a00a3fe707e49 (HTTP 200)
- [x] record facts on collateral a4523ec930b347d6a69a00a3fe707e49 (HTTP 200)
- [x] record facts on purpose_allocation 9a32eea7e1a946ac8dac62cfff83a748 (HTTP 200)
- [x] record facts on credit_request 3a33a32dd75f4cb0a3101857fe58c3fe (HTTP 200)
- [x] add repayment_source to credit_request 3a33a32dd75f4cb0a3101857fe58c3fe (HTTP 200)
- [x] add structure to collateral a4523ec930b347d6a69a00a3fe707e49 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral a4523ec930b347d6a69a00a3fe707e49 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] the appraisal fee is blocked (HTTP 409 gate_blocked)
- [x] the blockers name the Loan Estimate receipt or intent to proceed
- [x] a credit report fee is allowed

## EC-08: Monitoring information: hidden from the underwriter, the attempt is logged (AT-22)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Jessica M. Halvorson (HTTP 200)
- [x] add address to party f47eeaa3871e4b02b0f4573fd05eae8e (HTTP 200)
- [x] record facts on party f47eeaa3871e4b02b0f4573fd05eae8e (HTTP 200)
- [x] add financial_statement to party f47eeaa3871e4b02b0f4573fd05eae8e (HTTP 200)
- [x] record facts on financial_statement cc90e7f7942f44f0836668278ed10cc0 (HTTP 200)
- [x] add income_line to financial_statement cc90e7f7942f44f0836668278ed10cc0 (HTTP 200)
- [x] record facts on application 5c2425c942fc40f98ad5d2d483c92244 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 6a182052266344f986a6ca11e172bd80 (HTTP 200)
- [x] record facts on collateral 6a182052266344f986a6ca11e172bd80 (HTTP 200)
- [x] record facts on collateral 6a182052266344f986a6ca11e172bd80 (HTTP 200)
- [x] record facts on purpose_allocation 24c805c4f54d4b04819dd7df61b1da94 (HTTP 200)
- [x] record facts on credit_request b6776739a7504dec85780cf8d013b912 (HTTP 200)
- [x] add repayment_source to credit_request b6776739a7504dec85780cf8d013b912 (HTTP 200)
- [x] add structure to collateral 6a182052266344f986a6ca11e172bd80 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 6a182052266344f986a6ca11e172bd80 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record monitoring information (HTTP 200)
- [x] the underwriter is refused (HTTP 403 restricted)
- [x] the refusal does not leak the values
- [x] the application overview does not show the values to the underwriter
- [x] compliance reads the access log (HTTP 200)
- [x] the log holds the refused attempt of the underwriter
- [x] the underwriter can not read the log (HTTP 403 )

## EC-09: Bad input is refused with the documented error, and nothing is half-written

- [x] no X-LOS-User header (HTTP 401 no_user)
- [x] an unknown user (HTTP 401 no_user)
- [x] an underwriter can not take an application (HTTP 403 role)
- [x] an unknown channel code (HTTP 422 invalid_fact)
- [x] an unknown body field (HTTP 400 bad_request)
- [x] a body that is not JSON (HTTP 400 bad_request)
- [x] an application that does not exist (HTTP 404 not_found)
- [x] take a telephone application (HTTP 200)
- [x] a money amount as a JSON fraction (HTTP 400 bad_request)
- [x] a negative requested amount (HTTP 422 invalid_fact)
- [x] a date of birth of 2027-02-30 (HTTP 422 invalid_fact)
- [x] a date of birth in the future is refused
- [x] read the application (HTTP 200)
- [x] a refused party is not stored
- [x] add a valid party (HTTP 200)
- [x] record facts on party 46b1c95d21ad4d35ba8cc0610df1b5f7 (HTTP 200)
- [x] read the facts (HTTP 200)
- [x] a Tri value of Unknown is kept as Unknown

## EC-10: Acts out of order are refused by the workflow

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Devin K. Schroeder (HTTP 200)
- [x] add address to party fd86b2fa2d004779a34435bda16b5e28 (HTTP 200)
- [x] record facts on party fd86b2fa2d004779a34435bda16b5e28 (HTTP 200)
- [x] add financial_statement to party fd86b2fa2d004779a34435bda16b5e28 (HTTP 200)
- [x] add income_line to financial_statement 284745a7827d4108909f50ec4ee0be32 (HTTP 200)
- [x] record facts on application a5c0e3f04c984d5bbe1522893bb77d86 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request b9f7236bd5c147d7b785f7ffa8d74e6a (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request b9f7236bd5c147d7b785f7ffa8d74e6a (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] a decision before the application is complete (HTTP 409 )
- [x] consummation before approval (HTTP 409 )
- [x] acceptance of a commitment that does not exist (HTTP 409 workflow)
- [x] a credit review of an application that is not denied (HTTP 409 workflow)
- [x] the applicant withdraws (EC-18) (HTTP 200)
- [x] the status is withdrawn
- [x] a withdrawn application can not be completed (HTTP 409 workflow)
- [x] a second withdrawal is refused (HTTP 409 workflow)

## EC-11: Separation of duties: self-approval of overrides and parameters is refused

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Jessica M. Halvorson (HTTP 200)
- [x] add address to party 054741e86e72470ea914c377fb27c664 (HTTP 200)
- [x] record facts on party 054741e86e72470ea914c377fb27c664 (HTTP 200)
- [x] add financial_statement to party 054741e86e72470ea914c377fb27c664 (HTTP 200)
- [x] record facts on financial_statement 8ea564fc53ee49b2bc89270c6ab1fd11 (HTTP 200)
- [x] add income_line to financial_statement 8ea564fc53ee49b2bc89270c6ab1fd11 (HTTP 200)
- [x] record facts on application 1b284a8ade1c4a7f8814912681486581 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral b328f01d23564c6f901e221f48bfe206 (HTTP 200)
- [x] record facts on collateral b328f01d23564c6f901e221f48bfe206 (HTTP 200)
- [x] record facts on collateral b328f01d23564c6f901e221f48bfe206 (HTTP 200)
- [x] record facts on purpose_allocation c467183d8c1d4225a2ddfafa21673940 (HTTP 200)
- [x] record facts on credit_request 933ec229c6cf41a2aa541a542d688a04 (HTTP 200)
- [x] add repayment_source to credit_request 933ec229c6cf41a2aa541a542d688a04 (HTTP 200)
- [x] add structure to collateral b328f01d23564c6f901e221f48bfe206 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral b328f01d23564c6f901e221f48bfe206 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] an approver asks for an override (HTTP 200)
- [x] the same approver can not approve it (HTTP 403 control)
- [x] a loan officer can not approve it (HTTP 403 )
- [x] a second approver approves it (HTTP 200)
- [x] the administrator proposes a change of institution_name (HTTP 200)
- [x] the proposer can not approve the change (IC-7) (HTTP 403 control)
- [x] list users (HTTP 200)
- [x] the demonstration data has a second administrator to approve parameter changes

## EC-12: Territory: an applicant wholly outside the chartered territory (Johnson County)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Elise M. Brennan (HTTP 200)
- [x] add address to party d6065738dc3b49ed8534f4dc25f5e3e6 (HTTP 200)
- [x] record facts on party d6065738dc3b49ed8534f4dc25f5e3e6 (HTTP 200)
- [x] add financial_statement to party d6065738dc3b49ed8534f4dc25f5e3e6 (HTTP 200)
- [x] add income_line to financial_statement 478c6866283548f39651906dfbbd3523 (HTTP 200)
- [x] record facts on application 8a8105b9e4a1476dbbeee304b23683e2 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request e2765b3f83fc4597a2cd7b921ff24c13 (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request e2765b3f83fc4597a2cd7b921ff24c13 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-12 says board_policy_required
- [x] mark the application complete (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] G-03 blocks until the board-policy basis is on file
- [x] record facts on application 8a8105b9e4a1476dbbeee304b23683e2 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] check gate G-03 again (HTTP 200)
- [x] with the record on file AR-12 no longer blocks G-03

## EC-13: Flood: home in zone AE, 400,000 loan, designated; G-05 blocked until the policy and N-06 (AT-15)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Brian T. Oyen (HTTP 200)
- [x] add address to party 9366253f0d034ee3a27f350419edbdbc (HTTP 200)
- [x] record facts on party 9366253f0d034ee3a27f350419edbdbc (HTTP 200)
- [x] add financial_statement to party 9366253f0d034ee3a27f350419edbdbc (HTTP 200)
- [x] record facts on financial_statement c05e715cc30c4e21afcdf222095cf59d (HTTP 200)
- [x] add income_line to financial_statement c05e715cc30c4e21afcdf222095cf59d (HTTP 200)
- [x] record facts on application e3cb16a0ad5146dca891c0b89a8072b0 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] record facts on collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] record facts on collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] record facts on purpose_allocation eea4395fe0734a678d164802a97f2392 (HTTP 200)
- [x] record facts on credit_request c0cd312d658841d886bd6bc1905228a9 (HTTP 200)
- [x] add repayment_source to credit_request c0cd312d658841d886bd6bc1905228a9 (HTTP 200)
- [x] add structure to collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-16 says designated loan
- [x] rely on the appraisal (HTTP 200)
- [x] send the LE (HTTP 200)
- [x] LE received (HTTP 200)
- [x] intent to proceed (HTTP 200)
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] standards (HTTP 200)
- [x] approve (HTTP 200)
- [x] accept (HTTP 200)
- [x] executed terms (HTTP 200)
- [x] closing gate (HTTP 200)
- [x] G-05 names the missing flood insurance or N-06
- [x] send the flood notice N-06 (HTTP 200)
- [x] N-06 received (HTTP 200)
- [x] the flood escrow notice N-07 goes out (AR-16 already says escrow is required)
- [x] add insurance_policy to collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] closing gate (HTTP 200)
- [x] a 150,000 policy does not meet the 250,000 required coverage (AT-15)
- [x] add insurance_policy to collateral 05a6e976fb36446c9b68e9641ce200e3 (HTTP 200)
- [x] record that the 250,000 policy is in force (HTTP 200)
- [x] closing gate (HTTP 200)
- [x] the flood conditions DL-27 and DL-28 are met
- [x] the flood escrow condition DL-29 can be met
- Note: AR-16 rationale: The structure is in a special flood hazard area and the community takes part in the NFIP. Flood insurance of at least 250000.00 must be in force before the loan is made. Escrow of the premiums is required.
- Note: G-05 blockers for the flood loan: ['G05_INDETERMINATE_DETERMINATION', 'DL-05_NOT_MET', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-13_NOT_MET', 'DL-14_NOT_MET', 'DL-25_NOT_MET', 'DL-26_NOT_MET', 'DL-27_NOT_MET', 'DL-28_NOT_MET', 'DL-29_NOT_MET', 'G05_FLOOD_COVERAGE_SHORT']
- Note: With a 150,000 policy and the condition recorded (HTTP 200): G-05 blockers ['G05_INDETERMINATE_DETERMINATION', 'DL-05_NOT_MET', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-13_NOT_MET', 'DL-14_NOT_MET', 'DL-25_NOT_MET', 'DL-26_NOT_MET', 'G05_FLOOD_COVERAGE_SHORT']
- Note: G-05 blockers after N-06, N-07 and the 250,000 policy: ['G05_INDETERMINATE_DETERMINATION', 'DL-05_NOT_MET', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-13_NOT_MET', 'DL-14_NOT_MET', 'DL-25_NOT_MET', 'DL-26_NOT_MET']

## EC-15: A purpose edit that makes consumer use primary makes Regulation Z apply (AT-20)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Nathan R. Ostrander (HTTP 200)
- [x] add address to party 77ea84a815ce44d2b941a09f1e5545d1 (HTTP 200)
- [x] record facts on party 77ea84a815ce44d2b941a09f1e5545d1 (HTTP 200)
- [x] add financial_statement to party 77ea84a815ce44d2b941a09f1e5545d1 (HTTP 200)
- [x] add income_line to financial_statement f11b44f536fc4e189e55dbcf1a9c8e0b (HTTP 200)
- [x] record facts on application 1be69232cfa54347bb985219d10aacce (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 1241e6b0a47c430c8523706423153a16 (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 1241e6b0a47c430c8523706423153a16 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] mixed purposes with no analysis: AR-01 asks for the analysis (OI-07)
- [x] record facts on credit_request 1241e6b0a47c430c8523706423153a16 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] with the analysis: agricultural, Reg Z exempt
- [x] record facts on purpose_allocation 6fdc53cb48a64a30af881fbaa6c0a222 (HTTP 200)
- [x] record facts on purpose_allocation 64add71c135949ce85c5134a36e822ec (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] the old analysis (made at 58 percent farm use) does not still decide after the edit
- [x] record facts on credit_request 1241e6b0a47c430c8523706423153a16 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] with a new analysis AR-01 is consumer
- [x] AR-03 re-evaluates to covered
- [x] tasks (HTTP 200)
- Note: After the edit to 25 percent farm: AR-01 indeterminate, AR-03 indeterminate
- Note: Tasks after the change: []

## EC-16: Incomplete application: notice of incompleteness and the daily job

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Kristin E. Dahl (HTTP 200)
- [x] add address to party e26ef07ff6304d2eba395399f25fda11 (HTTP 200)
- [x] record facts on party e26ef07ff6304d2eba395399f25fda11 (HTTP 200)
- [x] add financial_statement to party e26ef07ff6304d2eba395399f25fda11 (HTTP 200)
- [x] add income_line to financial_statement cd53dc6f3b9447fa9f8d4400655f3153 (HTTP 200)
- [x] record facts on application 5b0181929f9847debc771392e8a3b453 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 8ecdbf704f7944c1ac7b602105393bc5 (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 8ecdbf704f7944c1ac7b602105393bc5 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] mark incomplete (HTTP 200)
- [x] the status is incomplete
- [x] an empty list of missing items is refused (HTTP 422 )
- [x] the notice of incompleteness N-02 goes out
- [x] N-02 lists the missing items
- [x] set the clock to 2027-04-20T09:00:00-06:00 (HTTP 200)
- [x] run the daily job 50 days later (HTTP 200)
- [x] read the application (HTTP 200)
- [x] the application is closed for incompleteness or still waits
- Note: Daily job: {'today': '2027-04-20', 'missed': 47, 'closed_incomplete': ['5b0181929f9847debc771392e8a3b453'], 'counteroffers_expired': [], 'escalations': []}
- Note: Status after the daily job: closed_incomplete

## EC-17: Counteroffer not accepted by the expiry date is closed by the daily job

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Mark L. Jepsen (HTTP 200)
- [x] add address to party 6736691575004e64b80097971b133e44 (HTTP 200)
- [x] record facts on party 6736691575004e64b80097971b133e44 (HTTP 200)
- [x] add financial_statement to party 6736691575004e64b80097971b133e44 (HTTP 200)
- [x] add income_line to financial_statement 84daed7c8acc4bf198b1c7328515252d (HTTP 200)
- [x] record facts on application 8ac8548c142b4727b0266b83e7c0770e (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 58b2c1576be74131b490e56f448a51cb (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 58b2c1576be74131b490e56f448a51cb (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] standards (HTTP 200)
- [x] record the exception for the reduced amount (HTTP 200)
- [x] counteroffer 450,000 (HTTP 200)
- [x] the status is counter_offered
- [x] set the clock to 2027-04-01T09:00:00-06:00 (HTTP 200)
- [x] run the daily job (HTTP 200)
- [x] read (HTTP 200)
- [x] an expired counteroffer leaves counter_offered
- [x] the expired counteroffer can not be accepted (HTTP 409 )
- Note: Status after expiry: denied

## EC-19: Names with diacritics, an apostrophe and a hyphen survive storage and search

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Nguyễn Thị Hương (HTTP 200)
- [x] add address to party 11e2dad59f854d5a9705c089c98e7c24 (HTTP 200)
- [x] record facts on party 11e2dad59f854d5a9705c089c98e7c24 (HTTP 200)
- [x] add financial_statement to party 11e2dad59f854d5a9705c089c98e7c24 (HTTP 200)
- [x] record facts on financial_statement 01dddc93ee25443192f31a74cdc864cf (HTTP 200)
- [x] add income_line to financial_statement 01dddc93ee25443192f31a74cdc864cf (HTTP 200)
- [x] record facts on application 62e3d5818fb942519336fa35caf0918f (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 5324e8c36bf145008b4bb4105fc42b6e (HTTP 200)
- [x] record facts on collateral 5324e8c36bf145008b4bb4105fc42b6e (HTTP 200)
- [x] record facts on collateral 5324e8c36bf145008b4bb4105fc42b6e (HTTP 200)
- [x] record facts on purpose_allocation 31a40041929348d6bf50daca52f3de5e (HTTP 200)
- [x] record facts on credit_request 2ffd98cad2914b5984200fa3a9c284df (HTTP 200)
- [x] add repayment_source to credit_request 2ffd98cad2914b5984200fa3a9c284df (HTTP 200)
- [x] add structure to collateral 5324e8c36bf145008b4bb4105fc42b6e (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 5324e8c36bf145008b4bb4105fc42b6e (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add evaluator Skunk River Valuation Services LLC (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] add the co-applicant (HTTP 200)
- [x] read (HTTP 200)
- [x] both names come back unchanged
- [x] search Nguyễn (HTTP 200)
- [x] a search for Nguyễn finds the party
- [x] search O'Brien (HTTP 200)
- [x] a search for O'Brien finds the party
- [x] search Müller (HTTP 200)
- [x] a search for Müller finds the party
- Note: co-applicant 13b66ad13a2046a4a8e1b039b26d2f01
