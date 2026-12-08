# System test results (generated)

API calls: 1120. Cases: 30. Passed: 28.

| Case | Title | Result | Checks | Failed |
| --- | --- | --- | --- | --- |
| HP-01 | Consumer rural home purchase, two applicants, from application to booked loan | pass | 97 | 0 |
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
| RC-01 | Customer service representative enters an application; only the loan officer prices and completes it | pass | 33 | 0 |
| RC-02 | Appraiser completes the appraisal of the order, and does not read the loan amount or the decision | pass | 44 | 0 |
| RC-03 | Examiner reads, changes nothing, and does not see the monitoring values | pass | 43 | 0 |
| RC-04 | Scored approval: bureau report, recommendation, decision, score disclosure and DL-30 at closing | FAIL | 90 | 1 |
| RC-05 | Scored denial: specific reasons, and the notice of action holds the score facts | FAIL | 63 | 1 |
| RC-06 | Compliance marks: missed Loan Estimate, attention until a fact arrives, and 'does not apply' | pass | 64 | 0 |
| RC-07 | Work lists of two loan officers, and unique application numbers | pass | 37 | 0 |

## HP-01: Consumer rural home purchase, two applicants, from application to booked loan

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Marcus J. Lindqvist (HTTP 200)
- [x] add address to party 1d011bd3641443958747216f8c573bf6 (HTTP 200)
- [x] record facts on party 1d011bd3641443958747216f8c573bf6 (HTTP 200)
- [x] add financial_statement to party 1d011bd3641443958747216f8c573bf6 (HTTP 200)
- [x] record facts on financial_statement 16f859b9b635417d9f23a341cdd9ea2c (HTTP 200)
- [x] add income_line to financial_statement 16f859b9b635417d9f23a341cdd9ea2c (HTTP 200)
- [x] add co_applicant Danielle R. Lindqvist (HTTP 200)
- [x] add address to party ea83f6c432b44e98bce46b9b8d20f89d (HTTP 200)
- [x] record facts on party ea83f6c432b44e98bce46b9b8d20f89d (HTTP 200)
- [x] add financial_statement to party ea83f6c432b44e98bce46b9b8d20f89d (HTTP 200)
- [x] record facts on financial_statement 0127f0c04e4f4f53a84fdcdd9d3ecfe6 (HTTP 200)
- [x] add income_line to financial_statement 0127f0c04e4f4f53a84fdcdd9d3ecfe6 (HTTP 200)
- [x] record facts on application 3fbfe233a03445baaa2b7041a37a1211 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 8187320fd566448e84a56695c2e92727 (HTTP 200)
- [x] record facts on collateral 8187320fd566448e84a56695c2e92727 (HTTP 200)
- [x] record facts on collateral 8187320fd566448e84a56695c2e92727 (HTTP 200)
- [x] record facts on purpose_allocation f5649f6ae7ad4f959852039b0ba20800 (HTTP 200)
- [x] record facts on credit_request 8dd9d7fa0d704cf8b4ca854f90822480 (HTTP 200)
- [x] add repayment_source to credit_request 8dd9d7fa0d704cf8b4ca854f90822480 (HTTP 200)
- [x] add structure to collateral 8187320fd566448e84a56695c2e92727 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 8187320fd566448e84a56695c2e92727 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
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
- [x] give the written list of settlement service providers (HTTP 200)
- [x] read the deadlines (HTTP 200)
- [x] DL-03 (provider list) is met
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
- [x] read deadlines (HTTP 200)
- [x] set the clock to 2027-03-09T09:00:00-06:00 (HTTP 200)
- [x] send N-05 (HTTP 200)
- [x] record the flood review (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] record facts on application 3fbfe233a03445baaa2b7041a37a1211 (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] consummate (HTTP 200)
- [x] the status is consummated
- [x] authorize the disbursement (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] record facts on collateral_link c020785c5b814ceeaedc854d46c12309 (HTTP 200)
- [x] add insurance_policy to collateral 8187320fd566448e84a56695c2e92727 (HTTP 200)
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
- Note: Determinations after the six TRID elements: {'AR-01': 'consumer', 'AR-02': 'dwelling', 'AR-03': 'covered', 'AR-04': 'covered', 'AR-05': 'not_hpml', 'AR-06': 'regime_a', 'AR-07': 'applies', 'AR-08': 'reportable', 'AR-09': 'not_required', 'AR-10': 'rural_home', 'AR-11': 'not_applicable', 'AR-12': 'in_territory', 'AR-13': 'appraisal_licensed_or_certified', 'AR-14': 'not_applicable', 'AR-15': 'within_limit', 'AR-16': 'not_in_sfha', 'AR-17': 'not_required', 'AR-18': 'not_applicable', 'AR-19': 'not_hvcre'}
- Note: G-05 blockers cleared, in order: ['G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-25_NOT_MET', 'DL-26_NOT_MET', 'G05_JOINT_INTENT_EVIDENCE_MISSING']

## HP-02: Agricultural operating loan to a family LLC, with owner guarantors, to booked loan

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Hartwig Prairie Grain, LLC (HTTP 200)
- [x] add address to party 8fe03381185241f38d7259e96ef866a3 (HTTP 200)
- [x] record facts on party 8fe03381185241f38d7259e96ef866a3 (HTTP 200)
- [x] add financial_statement to party 8fe03381185241f38d7259e96ef866a3 (HTTP 200)
- [x] add income_line to financial_statement bd1e0483ba2a433188f560700ed8b99a (HTTP 200)
- [x] add income_line to financial_statement bd1e0483ba2a433188f560700ed8b99a (HTTP 200)
- [x] record facts on application e9199326365146cf9971d0229d99f572 (HTTP 200)
- [x] add guarantor Karl D. Hartwig (HTTP 200)
- [x] record facts on party f8f739bcafbc4255a01afee62a548f72 (HTTP 200)
- [x] the officer can record that the owner owns the entity (party_relationship)
- [x] add guarantor Brenda K. Hartwig (HTTP 200)
- [x] record facts on party dc5a3877b83f45c7986e6c9a3d77e6b0 (HTTP 200)
- [x] the officer can record that the owner owns the entity (party_relationship)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 02e84f20b18c44acbe7b3f7a700123b1 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 02e84f20b18c44acbe7b3f7a700123b1 (HTTP 200)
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
- [x] record facts on application_party 8d2caf0a8676448aa3eac786e28f45a0 (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] consummate (HTTP 200)
- [x] the status is consummated
- [x] authorize the disbursement (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] record facts on collateral_link e945dc135b1f43bc9cde4b29c24d0619 (HTTP 200)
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
- [x] add address to party 6e6732ed09d84beda356d9d3bfa7c9d1 (HTTP 200)
- [x] record facts on party 6e6732ed09d84beda356d9d3bfa7c9d1 (HTTP 200)
- [x] add financial_statement to party 6e6732ed09d84beda356d9d3bfa7c9d1 (HTTP 200)
- [x] add income_line to financial_statement c4a803fae1c84843bfd4f8e14a95567f (HTTP 200)
- [x] record facts on application 371b59aa4100483f88ef45ab54214db1 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 60e0461b9c344a3f9bd08c6cf036e752 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 60e0461b9c344a3f9bd08c6cf036e752 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] record facts on credit_request 60e0461b9c344a3f9bd08c6cf036e752 (HTTP 200)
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
- [x] add address to party 5f8510848da245768efeec80ff63b7e6 (HTTP 200)
- [x] record facts on party 5f8510848da245768efeec80ff63b7e6 (HTTP 200)
- [x] add financial_statement to party 5f8510848da245768efeec80ff63b7e6 (HTTP 200)
- [x] add income_line to financial_statement 59d5e3a7aef14ad6bc1a2e7b2ce149f1 (HTTP 200)
- [x] record facts on application 0ca7d2deec254f5eb2d3086d236812d4 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 5ffd2c1d1df04f6cb6d4c74c3c7b0b60 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 5ffd2c1d1df04f6cb6d4c74c3c7b0b60 (HTTP 200)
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
- Note: Lock refused: [{'code': 'AR-08_MISSING', 'text': "Application A-2027-0008: The determination AR-08 of 's09-cr-1' is not on file.", 'spec_id': 'AR-08'}]

## EC-01: Rural home eligibility at the population line: 2,500 eligible, 2,501 not (AR-10)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Jessica M. Halvorson (HTTP 200)
- [x] add address to party 376e6f0644fb4cfc8cc604c5a92866c6 (HTTP 200)
- [x] record facts on party 376e6f0644fb4cfc8cc604c5a92866c6 (HTTP 200)
- [x] add financial_statement to party 376e6f0644fb4cfc8cc604c5a92866c6 (HTTP 200)
- [x] record facts on financial_statement eac16dfda3644bdca94da4cfc0503b07 (HTTP 200)
- [x] add income_line to financial_statement eac16dfda3644bdca94da4cfc0503b07 (HTTP 200)
- [x] record facts on application 1ea0768285164d44bfcb38219d19576c (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] record facts on collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] record facts on collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] record facts on purpose_allocation b118420586c24260ba2c94bfabe2b198 (HTTP 200)
- [x] record facts on credit_request 2db529460a95485d9df1edaaa3452927 (HTTP 200)
- [x] add repayment_source to credit_request 2db529460a95485d9df1edaaa3452927 (HTTP 200)
- [x] add structure to collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record facts on collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] population 2500 gives AR-10 rural_home
- [x] record facts on collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] population 2501 gives AR-10 ineligible
- [x] record facts on collateral 6576377976004e64bb1d050313e13665 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] population 1639 gives AR-10 rural_home

## EC-02: HPML at the line: APOR 6.550, APR 8.050 is HPML, 8.049 is not (AT-08)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Luis A. Castañeda (HTTP 200)
- [x] add address to party 246bc62e481b45a5b545ef1ef7690575 (HTTP 200)
- [x] record facts on party 246bc62e481b45a5b545ef1ef7690575 (HTTP 200)
- [x] add financial_statement to party 246bc62e481b45a5b545ef1ef7690575 (HTTP 200)
- [x] record facts on financial_statement d0166103c40946d09f7f82f9d0edca57 (HTTP 200)
- [x] add income_line to financial_statement d0166103c40946d09f7f82f9d0edca57 (HTTP 200)
- [x] record facts on application a84f27764a7240429db40576470aa46c (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 4fccc5e521b24cafbab70abb590dd7c7 (HTTP 200)
- [x] record facts on collateral 4fccc5e521b24cafbab70abb590dd7c7 (HTTP 200)
- [x] record facts on collateral 4fccc5e521b24cafbab70abb590dd7c7 (HTTP 200)
- [x] record facts on purpose_allocation be9c398e6eb34cbb849cfdbbd71f9e4c (HTTP 200)
- [x] record facts on credit_request 656297acc3b6474c9dac17a3c82a2d31 (HTTP 200)
- [x] add repayment_source to credit_request 656297acc3b6474c9dac17a3c82a2d31 (HTTP 200)
- [x] add structure to collateral 4fccc5e521b24cafbab70abb590dd7c7 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 4fccc5e521b24cafbab70abb590dd7c7 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record facts on collateral 4fccc5e521b24cafbab70abb590dd7c7 (HTTP 200)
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
- [x] add address to party ed97803878354a99aa3c33ad8f168c44 (HTTP 200)
- [x] record facts on party ed97803878354a99aa3c33ad8f168c44 (HTTP 200)
- [x] add financial_statement to party ed97803878354a99aa3c33ad8f168c44 (HTTP 200)
- [x] add income_line to financial_statement 4ba066fb4268463ca3636293252bfa57 (HTTP 200)
- [x] record facts on application 611455d1cb7646b198b7f6781105caa7 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 47bdd494119048958b5125f4773c45e1 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 47bdd494119048958b5125f4773c45e1 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] closing 2027-06-14 (age 35): YBS
- [x] record facts on credit_request 47bdd494119048958b5125f4773c45e1 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] closing 2027-06-15 (age 36): not YBS
- Note: AR-14 details on 2027-06-15: On 2027-06-15 the loan is young: no, beginning: no, small: no (gross cash farm income 412000.00 against the limit 350000.00). The loan is not a YBS loan.

## EC-04: Lending limit: 27.5M exposure plus 3.0M is blocked, plus 2.5M passes (AT-12)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Twin Rivers Agri-Holdings, Inc. (HTTP 200)
- [x] add address to party d974a4b4578b43eba87e2fc0a4c31f04 (HTTP 200)
- [x] record facts on party d974a4b4578b43eba87e2fc0a4c31f04 (HTTP 200)
- [x] add financial_statement to party d974a4b4578b43eba87e2fc0a4c31f04 (HTTP 200)
- [x] add income_line to financial_statement d21721491d5a4bcb94d1052f10fe20b6 (HTTP 200)
- [x] record facts on application c8aaf48971dd4efa9c270aaf5a42e3bb (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request b2953a4412fb439f92b4eed4d76735c3 (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request b2953a4412fb439f92b4eed4d76735c3 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] 3,000,000 more gives 30,500,000: over the 30,000,000 limit
- [x] mark the application complete (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] G-03 blocks the decision on AR-15
- [x] record facts on credit_request b2953a4412fb439f92b4eed4d76735c3 (HTTP 200)
- [x] record facts on purpose_allocation a582ad3fca8a4125955530de311332d7 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] 2,500,000 gives 30,000,000: at the limit, passes
- [x] an underwriter (authority 1,000,000) can not approve 2,500,000 (HTTP 403 )

## EC-05: Valuation type for a cash-rented farm at 250,000.00 / .01 / 1,000,000.01, and the business-loan exemption (AT-14)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Marilyn J. Eckhoff (HTTP 200)
- [x] add address to party bf216c8ea2c048309cc6e631d2170f19 (HTTP 200)
- [x] record facts on party bf216c8ea2c048309cc6e631d2170f19 (HTTP 200)
- [x] add financial_statement to party bf216c8ea2c048309cc6e631d2170f19 (HTTP 200)
- [x] add income_line to financial_statement f2df9200001647e29cb920917fc8908d (HTTP 200)
- [x] record facts on application 62b373c73e204eb188c2b2f0699ab717 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 1d09a02377db405ca1d66f52d8c18063 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 1d09a02377db405ca1d66f52d8c18063 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] record facts on credit_request 1d09a02377db405ca1d66f52d8c18063 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 250000.00 gives valuation
- [x] record facts on credit_request 1d09a02377db405ca1d66f52d8c18063 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 250000.01 gives appraisal_licensed_or_certified
- [x] record facts on credit_request 1d09a02377db405ca1d66f52d8c18063 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 1000000.00 gives appraisal_licensed_or_certified
- [x] record facts on credit_request 1d09a02377db405ca1d66f52d8c18063 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] transaction value 1000000.01 gives appraisal_certified
- [x] take the application (HTTP 200)
- [x] add applicant Gerald W. Vander Ploeg (HTTP 200)
- [x] add address to party 5aee848cd650498685bccf4521c3c785 (HTTP 200)
- [x] record facts on party 5aee848cd650498685bccf4521c3c785 (HTTP 200)
- [x] add financial_statement to party 5aee848cd650498685bccf4521c3c785 (HTTP 200)
- [x] add income_line to financial_statement 5a4c49ac0af449609b0facbbb9388040 (HTTP 200)
- [x] record facts on application 8da639754a874b2b9e93f3f7eda6e3a6 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 036cc3f9eac2468d9d0862fb7fc23422 (HTTP 200)
- [x] record facts on credit_request 036cc3f9eac2468d9d0862fb7fc23422 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 036cc3f9eac2468d9d0862fb7fc23422 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] 600,000 farm purchase repaid from crop income (not rent): exempt, a valuation is enough

## EC-06: Credit review request on day 31 is out of time: logged, no committee (AT-16)

- [x] set the clock to 2027-03-22T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Shawna L. Petersen (HTTP 200)
- [x] add address to party b444fff657c341c1ba70afd44f57150c (HTTP 200)
- [x] record facts on party b444fff657c341c1ba70afd44f57150c (HTTP 200)
- [x] add financial_statement to party b444fff657c341c1ba70afd44f57150c (HTTP 200)
- [x] add income_line to financial_statement 3427ea7c3fee49d4860fa67910d34ee3 (HTTP 200)
- [x] record facts on application ace44b257dc640e29d47ef196eebec90 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request d3572dd58dba42ce84281f2543a093a4 (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request d3572dd58dba42ce84281f2543a093a4 (HTTP 200)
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
- [x] add address to party 42fc71ca0e5b4d108d375e0eeeee480e (HTTP 200)
- [x] record facts on party 42fc71ca0e5b4d108d375e0eeeee480e (HTTP 200)
- [x] add financial_statement to party 42fc71ca0e5b4d108d375e0eeeee480e (HTTP 200)
- [x] record facts on financial_statement 571b4be21a4d4838940eb97db0b5f695 (HTTP 200)
- [x] add income_line to financial_statement 571b4be21a4d4838940eb97db0b5f695 (HTTP 200)
- [x] record facts on application 3e2f0bfce3bf4fb58e8ebbcee0c06f8c (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral a18f8bbd9fd3455b98ec2090ef862417 (HTTP 200)
- [x] record facts on collateral a18f8bbd9fd3455b98ec2090ef862417 (HTTP 200)
- [x] record facts on collateral a18f8bbd9fd3455b98ec2090ef862417 (HTTP 200)
- [x] record facts on purpose_allocation 9683df924c7145629a8740477cea6812 (HTTP 200)
- [x] record facts on credit_request 99506702b04c4a559fc4d6aff3c37367 (HTTP 200)
- [x] add repayment_source to credit_request 99506702b04c4a559fc4d6aff3c37367 (HTTP 200)
- [x] add structure to collateral a18f8bbd9fd3455b98ec2090ef862417 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral a18f8bbd9fd3455b98ec2090ef862417 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] read the deadlines (HTTP 200)
- [x] DL-01 counts BD-G and skips the observed holiday: due Wed 2027-07-07
- [x] mail the Loan Estimate on 2027-07-01 (HTTP 200)
- [x] read the deadlines (HTTP 200)
- [x] DL-02 counts BD-P (Saturday and observed Monday count): earliest Fri 2027-07-09
- [x] presumed receipt of the mailed LE is Mon 2027-07-05 (3 BD-P)
- Note: Earliest consummation after mailing: {'date': '2027-07-09', 'rows': [{'deadline_id': 150, 'deadline_rule_id': 'DL-02', 'title': 'Earliest consummation after Loan Estimate', 'due_at': '2027-07-09', 'status': 'open', 'class': 'M', 'method': 'not_before', 'trigger_event_id': 334, 'trigger_event': 'EV-05', 'satisfied_by_event_id': None, 'subject_id': '3e2f0bfce3bf4fb58e8ebbcee0c06f8c', 'calendar': 'BD-P', 'citation': '§ 1026.19(e)(1)(iii)(B)', 'note': ''}]}

## EC-07: Fees before the Loan Estimate: appraisal fee blocked by G-01, credit report fee allowed (AT-21)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Jessica M. Halvorson (HTTP 200)
- [x] add address to party 0399179b26ec4f648da445d03269a061 (HTTP 200)
- [x] record facts on party 0399179b26ec4f648da445d03269a061 (HTTP 200)
- [x] add financial_statement to party 0399179b26ec4f648da445d03269a061 (HTTP 200)
- [x] record facts on financial_statement a970761681e84e899d147297abb30f0e (HTTP 200)
- [x] add income_line to financial_statement a970761681e84e899d147297abb30f0e (HTTP 200)
- [x] record facts on application 7e9cd315e6d14bb39e4bb974ab2c8e31 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 394681003433459cbbe0d1218e399156 (HTTP 200)
- [x] record facts on collateral 394681003433459cbbe0d1218e399156 (HTTP 200)
- [x] record facts on collateral 394681003433459cbbe0d1218e399156 (HTTP 200)
- [x] record facts on purpose_allocation 16f070461de747a08419259757271462 (HTTP 200)
- [x] record facts on credit_request 097a4517f9e94c1e8602a70b74ac3b7f (HTTP 200)
- [x] add repayment_source to credit_request 097a4517f9e94c1e8602a70b74ac3b7f (HTTP 200)
- [x] add structure to collateral 394681003433459cbbe0d1218e399156 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 394681003433459cbbe0d1218e399156 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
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
- [x] add address to party 60e9ced407ee4d1db557e30c3422caff (HTTP 200)
- [x] record facts on party 60e9ced407ee4d1db557e30c3422caff (HTTP 200)
- [x] add financial_statement to party 60e9ced407ee4d1db557e30c3422caff (HTTP 200)
- [x] record facts on financial_statement b99e7e65c4c542a699df93cd978bb1fc (HTTP 200)
- [x] add income_line to financial_statement b99e7e65c4c542a699df93cd978bb1fc (HTTP 200)
- [x] record facts on application 2900607ac85f44bea1ee30f6599a12ad (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 754bfb778a25451cbdfae026b883e062 (HTTP 200)
- [x] record facts on collateral 754bfb778a25451cbdfae026b883e062 (HTTP 200)
- [x] record facts on collateral 754bfb778a25451cbdfae026b883e062 (HTTP 200)
- [x] record facts on purpose_allocation 07737bcfd7e04beeb24e71297d393d5f (HTTP 200)
- [x] record facts on credit_request f5a7a6ce0e1843319641bb8d2fbfa45d (HTTP 200)
- [x] add repayment_source to credit_request f5a7a6ce0e1843319641bb8d2fbfa45d (HTTP 200)
- [x] add structure to collateral 754bfb778a25451cbdfae026b883e062 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 754bfb778a25451cbdfae026b883e062 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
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
- [x] record facts on party 3d40b15881cf4860b51e9485fd9e7b44 (HTTP 200)
- [x] read the facts (HTTP 200)
- [x] a Tri value of Unknown is kept as Unknown

## EC-10: Acts out of order are refused by the workflow

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Devin K. Schroeder (HTTP 200)
- [x] add address to party e01b774a6076419daecb62ac4fbcb8fc (HTTP 200)
- [x] record facts on party e01b774a6076419daecb62ac4fbcb8fc (HTTP 200)
- [x] add financial_statement to party e01b774a6076419daecb62ac4fbcb8fc (HTTP 200)
- [x] add income_line to financial_statement ff829ea5e5da4841ac32abf1f29e3b6a (HTTP 200)
- [x] record facts on application beb2922ed739463cad59288c65ddada6 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request e93dfca02dfe4a9ab25e15b11f0392c3 (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request e93dfca02dfe4a9ab25e15b11f0392c3 (HTTP 200)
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
- [x] add address to party 2e45766fd938450592cda5d2ebca73cb (HTTP 200)
- [x] record facts on party 2e45766fd938450592cda5d2ebca73cb (HTTP 200)
- [x] add financial_statement to party 2e45766fd938450592cda5d2ebca73cb (HTTP 200)
- [x] record facts on financial_statement 25aa854467704b6488cca8c4249ae74c (HTTP 200)
- [x] add income_line to financial_statement 25aa854467704b6488cca8c4249ae74c (HTTP 200)
- [x] record facts on application f1449aeeaf794a5da5c362af7e7157c3 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral e315a4a2b1284d62b571f4c6e1ec6732 (HTTP 200)
- [x] record facts on collateral e315a4a2b1284d62b571f4c6e1ec6732 (HTTP 200)
- [x] record facts on collateral e315a4a2b1284d62b571f4c6e1ec6732 (HTTP 200)
- [x] record facts on purpose_allocation 34ee9569ac914155abf5069796a419ad (HTTP 200)
- [x] record facts on credit_request edd66ef03c5348e3891468452ca8633a (HTTP 200)
- [x] add repayment_source to credit_request edd66ef03c5348e3891468452ca8633a (HTTP 200)
- [x] add structure to collateral e315a4a2b1284d62b571f4c6e1ec6732 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral e315a4a2b1284d62b571f4c6e1ec6732 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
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
- [x] add address to party db2e261a8eaa4c4f8395570069cea0f3 (HTTP 200)
- [x] record facts on party db2e261a8eaa4c4f8395570069cea0f3 (HTTP 200)
- [x] add financial_statement to party db2e261a8eaa4c4f8395570069cea0f3 (HTTP 200)
- [x] add income_line to financial_statement 0d8c34ef647b44868782d9a0e4b42e79 (HTTP 200)
- [x] record facts on application ee3cb87727724e7f9818e0597b61f6fc (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 1bb635613a27482ba6f12c8f49f8143a (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 1bb635613a27482ba6f12c8f49f8143a (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-12 says board_policy_required
- [x] mark the application complete (HTTP 200)
- [x] check gate G-03 (HTTP 200)
- [x] G-03 blocks until the board-policy basis is on file
- [x] record facts on application ee3cb87727724e7f9818e0597b61f6fc (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] check gate G-03 again (HTTP 200)
- [x] with the record on file AR-12 no longer blocks G-03

## EC-13: Flood: home in zone AE, 400,000 loan, designated; G-05 blocked until the policy and N-06 (AT-15)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Brian T. Oyen (HTTP 200)
- [x] add address to party a8779c7ed0734ec39a434c07dcf40024 (HTTP 200)
- [x] record facts on party a8779c7ed0734ec39a434c07dcf40024 (HTTP 200)
- [x] add financial_statement to party a8779c7ed0734ec39a434c07dcf40024 (HTTP 200)
- [x] record facts on financial_statement 0ea35b6f243a4dcfbf71e70ae8006bc8 (HTTP 200)
- [x] add income_line to financial_statement 0ea35b6f243a4dcfbf71e70ae8006bc8 (HTTP 200)
- [x] record facts on application b9be8699268348a6b7557449cc1355a1 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] record facts on collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] record facts on collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] record facts on purpose_allocation 06c474f9ff6745cd9b5f70415fe62f9e (HTTP 200)
- [x] record facts on credit_request 65c5dd8f78ad41a5b19cfecf14e606e7 (HTTP 200)
- [x] add repayment_source to credit_request 65c5dd8f78ad41a5b19cfecf14e606e7 (HTTP 200)
- [x] add structure to collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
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
- [x] add insurance_policy to collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] closing gate (HTTP 200)
- [x] a 150,000 policy does not meet the 250,000 required coverage (AT-15)
- [x] add insurance_policy to collateral 9b9bf7cbe3f64983a79e8c6285180e5d (HTTP 200)
- [x] record that the 250,000 policy is in force (HTTP 200)
- [x] closing gate (HTTP 200)
- [x] the flood conditions DL-27 and DL-28 are met
- [x] the flood escrow condition DL-29 can be met
- Note: AR-16 rationale: The structure is in a special flood hazard area and the community takes part in the NFIP. Flood insurance of at least 250000.00 must be in force before the loan is made. Escrow of the premiums is required.
- Note: G-05 blockers for the flood loan: ['DL-05_NOT_MET', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-13_NOT_MET', 'DL-14_NOT_MET', 'DL-25_NOT_MET', 'DL-26_NOT_MET', 'DL-27_NOT_MET', 'DL-28_NOT_MET', 'DL-29_NOT_MET', 'G05_FLOOD_COVERAGE_SHORT']
- Note: With a 150,000 policy and the condition recorded (HTTP 200): G-05 blockers ['DL-05_NOT_MET', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-13_NOT_MET', 'DL-14_NOT_MET', 'DL-25_NOT_MET', 'DL-26_NOT_MET', 'G05_FLOOD_COVERAGE_SHORT']
- Note: G-05 blockers after N-06, N-07 and the 250,000 policy: ['DL-05_NOT_MET', 'G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-13_NOT_MET', 'DL-14_NOT_MET', 'DL-25_NOT_MET', 'DL-26_NOT_MET']

## EC-15: A purpose edit that makes consumer use primary makes Regulation Z apply (AT-20)

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Nathan R. Ostrander (HTTP 200)
- [x] add address to party b03e36e5df8648649f2b50e77dd52c4e (HTTP 200)
- [x] record facts on party b03e36e5df8648649f2b50e77dd52c4e (HTTP 200)
- [x] add financial_statement to party b03e36e5df8648649f2b50e77dd52c4e (HTTP 200)
- [x] add income_line to financial_statement 57b919d670aa4ba7905fbe5d2ff8baaf (HTTP 200)
- [x] record facts on application de9cb893be5e4df4a72af9b88f80786a (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request e7fff4e73d934adca45ba936dba8eb7d (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request e7fff4e73d934adca45ba936dba8eb7d (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] mixed purposes with no analysis: AR-01 asks for the analysis (OI-07)
- [x] record facts on credit_request e7fff4e73d934adca45ba936dba8eb7d (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] with the analysis: agricultural, Reg Z exempt
- [x] record facts on purpose_allocation 79279ccbdf3d40bda2c5b739ea051e06 (HTTP 200)
- [x] record facts on purpose_allocation 2b5299381940485196978e6fa415ebc2 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] the old analysis (made at 58 percent farm use) does not still decide after the edit
- [x] record facts on credit_request e7fff4e73d934adca45ba936dba8eb7d (HTTP 200)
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
- [x] add address to party 8a4e0cd78a0c4a89a82b69016d002908 (HTTP 200)
- [x] record facts on party 8a4e0cd78a0c4a89a82b69016d002908 (HTTP 200)
- [x] add financial_statement to party 8a4e0cd78a0c4a89a82b69016d002908 (HTTP 200)
- [x] add income_line to financial_statement f3226ed1f7954e58ada794de4620870a (HTTP 200)
- [x] record facts on application e38e8be16cad4b6ca8c552990c6ebf23 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request ff9eb2718b054325a7889dc96c8352be (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request ff9eb2718b054325a7889dc96c8352be (HTTP 200)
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
- Note: Daily job: {'today': '2027-04-20', 'missed': 46, 'missed_legal': 46, 'missed_warnings': 0, 'closed_incomplete': ['e38e8be16cad4b6ca8c552990c6ebf23'], 'counteroffers_expired': [], 'escalations': []}
- Note: Status after the daily job: closed_incomplete

## EC-17: Counteroffer not accepted by the expiry date is closed by the daily job

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] add applicant Mark L. Jepsen (HTTP 200)
- [x] add address to party 6142e029004f419f9e95c505c3db9d31 (HTTP 200)
- [x] record facts on party 6142e029004f419f9e95c505c3db9d31 (HTTP 200)
- [x] add financial_statement to party 6142e029004f419f9e95c505c3db9d31 (HTTP 200)
- [x] add income_line to financial_statement 5ab41a7e23c1499f8570e8503eb8c371 (HTTP 200)
- [x] record facts on application f8dcacdbf7d24a40ba2845d23e10da39 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 38beae56e39e4ffabc9463219eed72dd (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 38beae56e39e4ffabc9463219eed72dd (HTTP 200)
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
- [x] add address to party c81f0b5c2bcb42c690cbcfde20b88529 (HTTP 200)
- [x] record facts on party c81f0b5c2bcb42c690cbcfde20b88529 (HTTP 200)
- [x] add financial_statement to party c81f0b5c2bcb42c690cbcfde20b88529 (HTTP 200)
- [x] record facts on financial_statement 169d5bde9b544777b9f4d8d6235f4042 (HTTP 200)
- [x] add income_line to financial_statement 169d5bde9b544777b9f4d8d6235f4042 (HTTP 200)
- [x] record facts on application 24898b9b459948c6b96066a9d5f82c56 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 4b6a924cf9ee46329338829f5e1b3716 (HTTP 200)
- [x] record facts on collateral 4b6a924cf9ee46329338829f5e1b3716 (HTTP 200)
- [x] record facts on collateral 4b6a924cf9ee46329338829f5e1b3716 (HTTP 200)
- [x] record facts on purpose_allocation 38b315b8892442d2b64fa8799a2165cf (HTTP 200)
- [x] record facts on credit_request 97cd1f55a29a4fefa57e251fbf7cd6a9 (HTTP 200)
- [x] add repayment_source to credit_request 97cd1f55a29a4fefa57e251fbf7cd6a9 (HTTP 200)
- [x] add structure to collateral 4b6a924cf9ee46329338829f5e1b3716 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 4b6a924cf9ee46329338829f5e1b3716 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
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
- Note: co-applicant ad45c09c87e04cbba8367e7fde949d15

## RC-01: Customer service representative enters an application; only the loan officer prices and completes it

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Kayla R. Thorsen (HTTP 200)
- [x] add address to party bc064150c6e24dc2b4ecdbf9708d78dc (HTTP 200)
- [x] record facts on party bc064150c6e24dc2b4ecdbf9708d78dc (HTTP 200)
- [x] add financial_statement to party bc064150c6e24dc2b4ecdbf9708d78dc (HTTP 200)
- [x] record facts on financial_statement 38bfdc4cb7f34a30a5b4da186b2cfa3f (HTTP 200)
- [x] add income_line to financial_statement 38bfdc4cb7f34a30a5b4da186b2cfa3f (HTTP 200)
- [x] record facts on application 7578ad60914f46c8b63a485611db49d2 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral e2248901200343b09ecb60b2450232bd (HTTP 200)
- [x] record facts on collateral e2248901200343b09ecb60b2450232bd (HTTP 200)
- [x] record facts on collateral e2248901200343b09ecb60b2450232bd (HTTP 200)
- [x] record facts on purpose_allocation f2a3f730b9c742939c339788832a85f5 (HTTP 200)
- [x] record facts on credit_request 80d1e903786841d9a364192eaca0446f (HTTP 200)
- [x] add repayment_source to credit_request 80d1e903786841d9a364192eaca0446f (HTTP 200)
- [x] add structure to collateral e2248901200343b09ecb60b2450232bd (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral e2248901200343b09ecb60b2450232bd (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] the representative can not price the credit request (HTTP 403 role)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] the representative tried to price before the loan officer did
- [x] the loan officer prices the credit request
- [x] the representative can not mark the application complete (HTTP 403 role)
- [x] the representative can not record a condition event (HTTP 403 role)
- [x] the loan officer marks the application complete (HTTP 200)

## RC-02: Appraiser completes the appraisal of the order, and does not read the loan amount or the decision

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Paul D. Meier (HTTP 200)
- [x] add address to party eb309462b3d84a38bf7198275dfc4633 (HTTP 200)
- [x] record facts on party eb309462b3d84a38bf7198275dfc4633 (HTTP 200)
- [x] add financial_statement to party eb309462b3d84a38bf7198275dfc4633 (HTTP 200)
- [x] record facts on financial_statement 6ec81b6894ae4651ae18d547473f875d (HTTP 200)
- [x] add income_line to financial_statement 6ec81b6894ae4651ae18d547473f875d (HTTP 200)
- [x] record facts on application e7d7cc3c383045e2a22972284213e12a (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 47f8d6762080448daf10206bc22e6265 (HTTP 200)
- [x] record facts on collateral 47f8d6762080448daf10206bc22e6265 (HTTP 200)
- [x] record facts on collateral 47f8d6762080448daf10206bc22e6265 (HTTP 200)
- [x] record facts on purpose_allocation ccdca10dd8c7449e9c114886f1ead9e3 (HTTP 200)
- [x] record facts on credit_request 1320fd19287046598b8ba2addbd41358 (HTTP 200)
- [x] add repayment_source to credit_request 1320fd19287046598b8ba2addbd41358 (HTTP 200)
- [x] add structure to collateral 47f8d6762080448daf10206bc22e6265 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 47f8d6762080448daf10206bc22e6265 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] order a second appraisal from the same evaluator (HTTP 200)
- [x] the appraiser reads the order (HTTP 200)
- [x] the order shows the property address
- [x] the order does not show the loan amount
- [x] the loan officer, with no link to the evaluator, can not complete the appraisal (HTTP 403 )
- [x] the representative, with no link to the evaluator, can not complete the appraisal (HTTP 403 )
- [x] the credit analyst, with no link to the evaluator, can not complete the appraisal (HTTP 403 )
- [x] the appraiser completes it (HTTP 200)
- [x] add a second evaluator (HTTP 200)
- [x] the second evaluator is not the party of the appraiser
- [x] order an appraisal from the second evaluator (HTTP 200)
- [x] the appraiser can not complete the order of another evaluator (HTTP 403 )
- [x] the appraiser can not read the application with its credit request (HTTP 403 )
- [x] the appraiser can not read the decision (HTTP 403 )
- [x] the appraiser can not read the scorecard (HTTP 403 )
- [x] the appraiser can not add a credit request (HTTP 403 role)
- [x] the appraiser can not record a decision (HTTP 403 role)

## RC-03: Examiner reads, changes nothing, and does not see the monitoring values

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Paul D. Meier (HTTP 200)
- [x] add address to party 9d5ae3669d0a4df6bed580e5498e8dff (HTTP 200)
- [x] record facts on party 9d5ae3669d0a4df6bed580e5498e8dff (HTTP 200)
- [x] add financial_statement to party 9d5ae3669d0a4df6bed580e5498e8dff (HTTP 200)
- [x] record facts on financial_statement ce6bf1ddb6de4d4b918fe4f4b5fdc72e (HTTP 200)
- [x] add income_line to financial_statement ce6bf1ddb6de4d4b918fe4f4b5fdc72e (HTTP 200)
- [x] record facts on application fd965b4c774d449e9349ef30019df66d (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 016c611355e14381be5dc8512a74d341 (HTTP 200)
- [x] record facts on collateral 016c611355e14381be5dc8512a74d341 (HTTP 200)
- [x] record facts on collateral 016c611355e14381be5dc8512a74d341 (HTTP 200)
- [x] record facts on purpose_allocation 5bbd9a54b382410f85e3b478c366b501 (HTTP 200)
- [x] record facts on credit_request 51c21025b9554ca0a8af6cba33b608bd (HTTP 200)
- [x] add repayment_source to credit_request 51c21025b9554ca0a8af6cba33b608bd (HTTP 200)
- [x] add structure to collateral 016c611355e14381be5dc8512a74d341 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 016c611355e14381be5dc8512a74d341 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] record monitoring information (HTTP 200)
- [x] read the list of operations (HTTP 200)
- [x] the list holds the POST operations
- [x] each of the 62 POST operations refuses the examiner (HTTP 403)
- [x] no read of a staff role refuses the examiner
- [x] no read fails with a server error
- [x] the examiner reads /applications/{id} (HTTP 200)
- [x] the examiner reads /applications/{id}/determinations (HTTP 200)
- [x] the examiner reads /applications/{id}/deadlines (HTTP 200)
- [x] the examiner reads /applications/{id}/events (HTTP 200)
- [x] the examiner reads /applications/{id}/regimes (HTTP 200)
- [x] the examiner reads /applications/{id}/underwriting (HTTP 200)
- [x] the monitoring values are refused (HTTP 403 )
- [x] the refusal does not leak the values
- [x] the examiner reads the access log (HTTP 200)
- [x] the access log holds the refused attempt of the examiner

## RC-04: Scored approval: bureau report, recommendation, decision, score disclosure and DL-30 at closing

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Anna K. Sorensen (HTTP 200)
- [x] add address to party 9e6e3bc6cf8f4dbdb24ffc1eda069a9d (HTTP 200)
- [x] record facts on party 9e6e3bc6cf8f4dbdb24ffc1eda069a9d (HTTP 200)
- [x] add financial_statement to party 9e6e3bc6cf8f4dbdb24ffc1eda069a9d (HTTP 200)
- [x] record facts on financial_statement e1851531dca6459d9d53113b3cc16829 (HTTP 200)
- [x] add income_line to financial_statement e1851531dca6459d9d53113b3cc16829 (HTTP 200)
- [x] record facts on application 5f7939d9a1fe4a2ab4294e64e69283a0 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] record facts on collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] record facts on collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] record facts on purpose_allocation 79523a7d626946a78271c2b240653e14 (HTTP 200)
- [x] record facts on credit_request 8e850e6ffa584aa68dfbc78c7048fb25 (HTTP 200)
- [x] add repayment_source to credit_request 8e850e6ffa584aa68dfbc78c7048fb25 (HTTP 200)
- [x] add structure to collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] get the credit report from the bureau (HTTP 200)
- [x] read the credit reports (HTTP 200)
- [x] right after the pull, the report has the source third_party
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] the tax ID gives the score 765 (P-14)
- [x] read the credit reports (HTTP 200)
- [x] the report is of the fictional bureau
- [ ] after the pricing names it, the report still has the source  
  Got: `{"credit_report_id": "193ae1f6692e4cc78e88a76d13357291", "cra_name": "Dewey, Scorem & Howe Credit Bureau", "cra_address": "1 Algorithm Way, Nowhere, IA 50000", "cra_phone": "515-555-0100", "pulled_at": "2027-03-01T09:00:00-06:00", "permissible_purpose": "credit_transaction", "used_in_decision": "Unknown", "used_in_pricing": true, "source": null, "scores": [{"credit_score_id": "c43fda6e304f4a1191042d5a1e9cd0f2", "score": 765, "model_name": "DSH Score", "model_version": "1.0", "score_date": "2027-03-01", "range_low": 300, "range_high": 850, "key_factors": [{"code": "short_history", "text": "The credit history is short"}, {"code": "few_account_types", "text": "There are few types of credit accounts"}]}]}`
- [x] the range is 300 to 850
- [x] a score of 740 or more has two key factors
- [x] record facts on collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] read the scorecard (HTTP 200)
- [x] the scorecard recommends approve
- [x] rely on the appraisal (HTTP 200)
- [x] send the appraisal copy N-03 (HTTP 200)
- [x] send N-08-LE (HTTP 200)
- [x] record the receipt of N-08-LE (HTTP 200)
- [x] give the list of settlement service providers (HTTP 200)
- [x] record the intent to proceed (HTTP 200)
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] record the underwriting standards (HTTP 200)
- [x] a user with authority records the scored approval (HTTP 200)
- [x] the status is approved
- [x] read the decision (HTTP 200)
- [x] the basis of the decision is scored
- [x] the decision names the credit report as used
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-18: the credit score disclosure (1 to 4 unit residential real property)
- [x] communicate the approval (HTTP 200)
- [x] the applicant accepts (HTTP 200)
- [x] executed terms (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] the closing gate blocks for DL-30 before the score disclosure
- [x] send the credit score disclosure (HTTP 200)
- [x] read the disclosure (HTTP 200)
- [x] the credit score disclosure holds '765'
- [x] the credit score disclosure holds '300'
- [x] the credit score disclosure holds '850'
- [x] the credit score disclosure holds 'Dewey, Scorem & Howe'
- [x] the credit score disclosure holds '(fictional)'
- [x] read the closing gate G-05 (HTTP 200)
- [x] the closing gate does not block for DL-30 after the disclosure
- [x] send N-08-CD (HTTP 200)
- [x] record the receipt of N-08-CD (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] read deadlines (HTTP 200)
- [x] set the clock to 2027-03-09T09:00:00-06:00 (HTTP 200)
- [x] send N-05 (HTTP 200)
- [x] record the flood review (HTTP 200)
- [x] read the closing gate G-05 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] consummate (HTTP 200)
- [x] the status is consummated
- [x] authorize the disbursement (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] record facts on collateral_link c6e1b768d1d64d5aa76959768de3510b (HTTP 200)
- [x] add insurance_policy to collateral 261caa8ae7fb4b60a9efc709bf72165f (HTTP 200)
- [x] list disbursements (HTTP 200)
- [x] release the funds (HTTP 200)
- [x] the status is funded
- [x] book the loan (HTTP 200)
- [x] the status is booked
- Note: G-05 blockers cleared: ['G05_BEFORE_EARLIEST_CONSUMMATION_DATE', 'DL-25_NOT_MET', 'DL-26_NOT_MET']

## RC-05: Scored denial: specific reasons, and the notice of action holds the score facts

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Travis J. Voss (HTTP 200)
- [x] add address to party 3a4b98f96e424c8c972951338ee60631 (HTTP 200)
- [x] record facts on party 3a4b98f96e424c8c972951338ee60631 (HTTP 200)
- [x] add financial_statement to party 3a4b98f96e424c8c972951338ee60631 (HTTP 200)
- [x] record facts on financial_statement 80990667f5654b25b83582adb4cf6ece (HTTP 200)
- [x] add income_line to financial_statement 80990667f5654b25b83582adb4cf6ece (HTTP 200)
- [x] record facts on application ae6f25e0a05045048c716852545eccd1 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral eaad83204a2047ae994c468e747e27c1 (HTTP 200)
- [x] record facts on collateral eaad83204a2047ae994c468e747e27c1 (HTTP 200)
- [x] record facts on collateral eaad83204a2047ae994c468e747e27c1 (HTTP 200)
- [x] record facts on purpose_allocation 94a0f9075ce94cef9215b42491ed33bd (HTTP 200)
- [x] record facts on credit_request 229bda337da8455f8b865a3165a13aa6 (HTTP 200)
- [x] add repayment_source to credit_request 229bda337da8455f8b865a3165a13aa6 (HTTP 200)
- [x] add structure to collateral eaad83204a2047ae994c468e747e27c1 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral eaad83204a2047ae994c468e747e27c1 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] get the credit report from the bureau (HTTP 200)
- [x] read the credit reports (HTTP 200)
- [x] right after the pull, the report has the source third_party
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] the tax ID gives the score 540 (P-14)
- [x] read the credit reports (HTTP 200)
- [x] a score below 740 has four key factors
- [x] read the scorecard (HTTP 200)
- [x] the scorecard recommends decline
- [x] mark the application complete (HTTP 200)
- [x] record the lending limit check (HTTP 200)
- [x] a user with authority records the scored denial (HTTP 200)
- [x] read the decision (HTTP 200)
- [x] the basis is scored
- [x] the reasons are those of the score
- [x] no reason is 'failed to score' or 'internal standards' (specification 3.11)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-17 gives content_required
- [x] a second user confirms (HTTP 200)
- [x] send N-01 (HTTP 200)
- [x] read the notice state (HTTP 200)
- [x] read N-01 as sent (HTTP 200)
- [x] the notice of action holds '540'
- [x] the notice of action holds '300'
- [x] the notice of action holds '850'
- [x] the notice of action holds 'Dewey, Scorem & Howe'
- [ ] the notice of action holds '(fictional)'  
  Got: `NOTICE OF ACTION TAKEN

Creditor: Demonstration Farm Credit, ACA
Address: 1204 S Duff Ave, Ames, IA 50010

ACTION TAKEN
Your application for credit was denied.

PRINCIPAL REASONS FOR THIS ACTION
1. One or more accounts have payments that are past due
2. The report shows a collection account or a public record
3. The balances on revolving accounts are high in relation to the limits
4. A payment was late in the last twelve months

EQUAL CREDIT OPPORTUNITY NOTICE
The Federal Equal Credit Opportunity Act prohibits creditors from discriminating against credit applicants on the basis of race, color, religion, national origin, sex, marital status or age (if the applicant can enter into a binding contract). It also prohibits discrimination because all or part of the applicant's income comes from a public assistance program. It also prohibits discrimination because the applicant has in good faith ...`
- [x] the notice of action holds '1 Algorithm Way'
- [x] the notice of action holds '515-555-0100'
- [x] the notice of action holds 'One or more accounts have payments that are past due'
- [x] the notice of action holds 'The report shows a collection account or a public record'
- [x] the notice of action holds 'The balances on revolving accounts are high in relation to the limits'
- [x] the notice of action holds 'A payment was late in the last twelve months'
- [x] the notice states: the agency did not decide (AR-17)
- [x] the notice states: a free report (AR-17)
- [x] the notice states: dispute (AR-17)

## RC-06: Compliance marks: missed Loan Estimate, attention until a fact arrives, and 'does not apply'

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Megan E. Haugen (HTTP 200)
- [x] add address to party b08280b9f47d4efca1669df83e13278b (HTTP 200)
- [x] record facts on party b08280b9f47d4efca1669df83e13278b (HTTP 200)
- [x] add financial_statement to party b08280b9f47d4efca1669df83e13278b (HTTP 200)
- [x] record facts on financial_statement 275ecd04d6df4ed487a8163a9cdc1e6d (HTTP 200)
- [x] add income_line to financial_statement 275ecd04d6df4ed487a8163a9cdc1e6d (HTTP 200)
- [x] record facts on application ecddc10663ea4def93aaf6c2c2786882 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 08c7db3f036b43ebbd42d02b9e3ae096 (HTTP 200)
- [x] record facts on collateral 08c7db3f036b43ebbd42d02b9e3ae096 (HTTP 200)
- [x] record facts on collateral 08c7db3f036b43ebbd42d02b9e3ae096 (HTTP 200)
- [x] record facts on purpose_allocation bb7ef2cd0f01441695aca7d771c4b88e (HTTP 200)
- [x] record facts on credit_request 8ad910a0901744598a27ee9a170196b8 (HTTP 200)
- [x] add repayment_source to credit_request 8ad910a0901744598a27ee9a170196b8 (HTTP 200)
- [x] add structure to collateral 08c7db3f036b43ebbd42d02b9e3ae096 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 08c7db3f036b43ebbd42d02b9e3ae096 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] AR-10 is indeterminate with no population
- [x] read the compliance marks (HTTP 200)
- [x] an indeterminate rule gives 'attention'
- [x] record facts on collateral 08c7db3f036b43ebbd42d02b9e3ae096 (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] read the compliance marks (HTTP 200)
- [x] after the fact arrives the mark is 'in compliance'
- [x] take the application (HTTP 200)
- [x] add applicant Gerald W. Vander Ploeg (HTTP 200)
- [x] add address to party cbada7dc49d24de1ac19d04970d22e18 (HTTP 200)
- [x] record facts on party cbada7dc49d24de1ac19d04970d22e18 (HTTP 200)
- [x] add financial_statement to party cbada7dc49d24de1ac19d04970d22e18 (HTTP 200)
- [x] add income_line to financial_statement 84428db1241b4703962d2b33efa4639f (HTTP 200)
- [x] record facts on application bd586bdec13e4a40b76240897e623511 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add repayment_source to credit_request 4049efca558044739e9c18464817b3ce (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on credit_request 4049efca558044739e9c18464817b3ce (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] run the rules (HTTP 200)
- [x] list the determinations (HTTP 200)
- [x] read the compliance marks (HTTP 200)
- [x] an agricultural loan: Truth in Lending does not apply
- [x] set the clock to 2027-03-09T09:00:00-06:00 (HTTP 200)
- [x] run the daily job (HTTP 200)
- [x] read the deadlines (HTTP 200)
- [x] DL-01 is missed
- [x] read the compliance marks (HTTP 200)
- [x] a missed Loan Estimate gives 'out of compliance'
- [x] the mark names DL-01 with its citation
- [x] read the dashboard (HTTP 200)
- [x] the dashboard has a row for each of the two applications

## RC-07: Work lists of two loan officers, and unique application numbers

- [x] set the clock to 2027-03-01T09:00:00-06:00 (HTTP 200)
- [x] take the application (HTTP 200)
- [x] a new application has the status received
- [x] add applicant Joel P. Bakke (HTTP 200)
- [x] add address to party b87658f6b8b94328a7b33c26c10df825 (HTTP 200)
- [x] record facts on party b87658f6b8b94328a7b33c26c10df825 (HTTP 200)
- [x] add financial_statement to party b87658f6b8b94328a7b33c26c10df825 (HTTP 200)
- [x] record facts on financial_statement f31356cf2b3c48f3a3b52bdbbe457fb4 (HTTP 200)
- [x] add income_line to financial_statement f31356cf2b3c48f3a3b52bdbbe457fb4 (HTTP 200)
- [x] record facts on application 1189c9c538b544a69d50c10fbda34e22 (HTTP 200)
- [x] add the credit request (HTTP 200)
- [x] add the collateral (HTTP 200)
- [x] read the application (HTTP 200)
- [x] record facts on collateral 2d1c7dcd825249f38f09e939ea5b5208 (HTTP 200)
- [x] record facts on collateral 2d1c7dcd825249f38f09e939ea5b5208 (HTTP 200)
- [x] record facts on collateral 2d1c7dcd825249f38f09e939ea5b5208 (HTTP 200)
- [x] record facts on purpose_allocation 6c89d0acf72646e79a92d97fd8bf4021 (HTTP 200)
- [x] record facts on credit_request 61cddb0e857246afb556c460328ee87d (HTTP 200)
- [x] add repayment_source to credit_request 61cddb0e857246afb556c460328ee87d (HTTP 200)
- [x] add structure to collateral 2d1c7dcd825249f38f09e939ea5b5208 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] add flood_determination to collateral 2d1c7dcd825249f38f09e939ea5b5208 (HTTP 200)
- [x] read the clock (HTTP 200)
- [x] price the credit request (HTTP 200)
- [x] add the evaluator (HTTP 200)
- [x] order the appraisal (HTTP 200)
- [x] complete the appraisal (HTTP 200)
- [x] the second officer takes one (HTTP 200)
- [x] read the work lists of u-officer (HTTP 200)
- [x] read the work lists of u-officer2 (HTTP 200)
- [x] only the first officer sees the first application
- [x] only the second officer sees the second application
- [x] no application is in the two lists
- [x] list the applications (HTTP 200)
- [x] each application number is unique
- [x] each number has the form A-<year>-<four digits>
- [x] a new number has the year of the clock
