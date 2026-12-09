# Institution decisions

These are working assumptions of a proof of concept. No lawyer made them. A counsel and a compliance officer must review each one before any real use. Nothing here is legal advice.

The project owner plays the institution, its counsel and its compliance officer, so that the work is not blocked. The research was done on 2026-12-04. Each source was read on that date. Where a section says "no published example", no published example was found, and the answer is a project choice. The machine-readable form of this file is `decisions.csv`.

## Profile of the fictional institution

| Item | Value |
| --- | --- |
| Name | Demonstration Farm Credit, ACA. The name is invented. No real institution has it. |
| Type | `ACA`, with a production credit association and a federal land credit association as subsidiaries |
| Territory | 25 contiguous counties in central Iowa (`territory.csv`). The list is invented. The real lender of these counties is not this institution. |
| Size | Loans of 1,670,000,000 USD at the last fiscal year end. Total assets about 1.74 billion USD. The figures are those of a real association of medium size, rounded. |
| Time zone | America/Chicago |
| Home loans | Closed-end rural home loans, held in portfolio. No open-end lines. |

This institution is fictional. Never present it as a real one.

## Sample data

`data/reference/apor.csv` is sample data. It is not a copy of a published table. The rate of 6.550 for a fixed 30-year loan with the table date 2027-03-01 is the rate that acceptance test AT-08 needs. A real institution loads the weekly tables that the FFIEC publishes.

## P-0: The institution

- Question: What is the institution?
- Answer: The fictional institution above.
- Basis: Invented for the demonstration. No published example applies.

## OI-01: HMDA financial institution

- Question: Is the institution a financial institution under Regulation C 1003.2(g)?
- Answer: Yes for closed-end loans. No for open-end lines. It reports through the subsidiary that makes its home loans, under agency code 7.
- Basis: An FCS association is a nondepository financial institution. Real associations meet the 25 closed-end test. Reporting is also the more restrictive reading. Confidence: high for closed-end, medium for the agency code.
- Review needed: which legal entity reports, the for-profit status of a cooperative, the MSA location test and the agency code.
- Sources:
  - [FFIEC HMDA Platform, 2024 filer list](https://ffiec.cfpb.gov/v2/data-browser-api/view/filers?years=2024)
  - [FFIEC HMDA Platform, institution record of a real association](https://ffiec.cfpb.gov/v2/public/institutions/5493002RKLPCGAVLNC16/year/2024)
  - [FFIEC HMDA Data Browser, 2024 LAR of the same institution](https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?years=2024&leis=5493002RKLPCGAVLNC16)
  - [FFIEC, A Guide to HMDA Reporting (2024)](https://www.federalreserve.gov/supervisionreg/caletters/CA%2024-3%20attachment.pdf)
  - [FCA Informational Memorandum on Regulation C (2005-04-13)](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/102/IM-HomeMortgageDisclosureActReportingRequirements.pdf)
  - [CFPB Regulation C 1003.2](https://www.consumerfinance.gov/rules-policy/regulations/1003/2/)
  - [CFPB Regulation C 1003.3](https://www.consumerfinance.gov/rules-policy/regulations/1003/3/)

## OI-02: Small-creditor exemption from HPML escrow

- Question: Does the institution qualify under 1026.35(b)(2)(iii)?
- Answer: Yes, if four conditions hold: assets under 2.785 billion USD for 2026; at most 2,000 first-lien loans sold or transferred; one first-lien loan in a rural or underserved county; no escrow accounts.
- Basis: A 1.7 billion USD association passes the asset test. The 2027 threshold was not published on 2026-12-04. Confidence: medium-high.
- Review needed: rural or underserved status, no escrow accounts, the 2027 threshold.
- Sources:
  - [CFPB final rule on the asset-size threshold (2026-01-07)](https://www.govinfo.gov/content/pkg/FR-2026-01-07/pdf/2026-00085.pdf)
  - [CFPB Regulation Z 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/)
  - [FCA Informational Memorandum (2020-05-14)](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/266/HMDAThresholdsMortgageTransferComplianceGuidanceInfoMemo.pdf)
  - [Annual report of a real association (2025)](https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf)

## OI-03a: Prompt notice of a credit decision

- Question: How many days is "prompt" under 12 CFR 617.7300?
- Answer: 30 calendar days after the application is complete. Internal target: 15 days. Adverse notices go by certified mail.
- Basis: The FCA examination manual reads "prompt" as within 30 days per ECOA. Confidence: high.
- Sources:
  - [FCA Examination Manual EM-33.2](https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/33.2.pdf)
  - [12 CFR 617.7300](https://www.law.cornell.edu/cfr/text/12/617.7300)
  - [FCA Borrower rights FAQs](https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights)
  - [CFPB Regulation B 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/)

## OI-03b: Flood notice lead time

- Question: How many days before closing is a reasonable time (12 CFR 614.4955(c))?
- Answer: 10 calendar days. A shorter period needs a documented reason.
- Basis: The agencies generally regard 10 calendar days as reasonable. Confidence: high.
- Review needed: read a current 614.4955(c) page. The research read it only inside the Q&A.
- Sources:
  - [Interagency flood Questions and Answers, 87 FR 32826](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm)

## OI-03c: Notice to a business applicant with revenue over 1 million USD

- Question: How many days is a reasonable time (1002.9(a)(3)(ii))?
- Answer: 30 days after the application is complete. One written notice path for all applicants.
- Basis: Comments 9(a)(3)-4 and 9(a)(3)-5. Confidence: high.
- Sources:
  - [CFPB Regulation B interpretation of 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/interp-9/)

## OI-03d: Time to cure an incomplete application

- Question: How long does the applicant have to supply missing information (1002.9(c)(2))?
- Answer: 30 calendar days from the date of the notice. The notice states a calendar date.
- Basis: No agency gives a number. This is a reasoned default that mirrors the 30-day decision clock. No published example with a number was found. Confidence: medium.
- Review needed: compliance must pick the number.
- Sources:
  - [CFPB Regulation B 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/)
  - [CFPB Regulation B Sample Form C-6](https://files.consumerfinance.gov/f/documents/cfpb-reg-b-appx-c-6_sample-form.pdf)
  - [CFPB Regulation B interpretation of 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/interp-9/)
  - [FCA Examination Manual EM-33.2](https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/33.2.pdf)

## OI-04: Business day

- Question: Which business day definition governs the 3-business-day periods in Reg B 1002.14 and Reg Z 1026.35(c)?
- Answer: The general definition (`BD-G`): Monday to Friday, without the observed federal holidays and the days in `office_closed.csv`. Saturday does not count. A separate precise calendar serves TRID and rescission.
- Basis: Reg Z 1026.2(a)(6) and comment 2(a)(6)-2. Reg B has no definition. Not counting Saturday gives more lead time. Confidence: medium-high.
- Sources:
  - [CFPB Regulation Z 1026.2](https://www.consumerfinance.gov/rules-policy/regulations/1026/2/)
  - [CFPB Regulation Z interpretation of 1026.2](https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-2/)
  - [CFPB ECOA Valuations Rule factsheet](https://files.consumerfinance.gov/f/documents/cfpb_ecoa-valuation_delivery-of-appraisals-factsheet.pdf)
  - [CFPB Regulation Z interpretation of 1026.35](https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-35/)

## OI-05: Flood insurance cap

- Question: Is required flood insurance capped at insurable value, and how is it allocated across buildings?
- Answer: Yes. Required coverage is the lesser of the principal balance and the NFIP maximum for the building, which is capped at insurable value. With several buildings, compute each, add them, and cap the total at the loan balance. Each building in a special flood hazard area must have some coverage.
- Basis: Interagency Q&As Amount 2, 6 and 7. Confidence: high.
- Review needed: the method to set insurable value.
- Sources:
  - [Interagency flood Questions and Answers, 87 FR 32826](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm)

## OI-06: Allocation of stock and charges

- Question: How are borrower stock and origination charges allocated among loans closed together (12 CFR 617.7125(c))?
- Answer: Pro rata by principal. A charge of one loan goes to that loan. Shared charges go pro rata by principal. Compute the effective rate for each loan. Record the method in a board policy.
- Basis: The regulation leaves the method to the institution. No published example of a specific method was found. Confidence: medium.
- Review needed: compliance approves the method.
- Sources:
  - [12 CFR 617.7125](https://www.law.cornell.edu/cfr/text/12/617.7125)
  - [FCA Borrower rights FAQs](https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights)
  - [Annual report of a real association (2025)](https://www.farmcrediteast.com/-/media/farm-credit-east/financial-highlights/2025/Farm-Credit-East-2025-Annual-Report.ashx)

## OI-07: Primary purpose of a mixed-use loan

- Question: How is the primary purpose documented?
- Answer: At application, record the four factors of Reg Z comment 3(a)-3, the written statement of purpose and the homestead share of value. Classify the loan as agricultural purpose when the property is used primarily for agriculture. Store the inputs and the decision maker. Where doubt remains, give TILA disclosures.
- Basis: Reg Z comment 3(a)-8 covers a farm purchase with a homestead. Reg C allows any reasonable standard. No FCA documentation standard was found. Confidence: medium.
- Review needed: compliance approves the worksheet and any numeric rule of thumb.
- Sources:
  - [CFPB Regulation Z interpretation of 1026.3](https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-3/)
  - [CFPB Regulation C 1003.3](https://www.consumerfinance.gov/rules-policy/regulations/1003/3/)
  - [FCA Informational Memorandum on Regulation C (2005-04-13)](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/102/IM-HomeMortgageDisclosureActReportingRequirements.pdf)

## OI-08: Qualified mortgages and ability to repay

- Question: Which consumer loans are qualified mortgages?
- Answer: Each consumer-purpose, dwelling-secured, closed-end rural home loan is subject to ability-to-repay. The institution holds them in portfolio as small-creditor portfolio qualified mortgages (1026.43(e)(5)). It falls back to General QM or documented non-QM ATR.
- Basis: FCA memos explain the small-creditor thresholds for System institutions. No association states its QM policy publicly. Confidence: medium.
- Review needed: small-creditor status with the combined assets of the ACA and its subsidiaries; whether loans are sold.
- Sources:
  - [FCA Informational Memorandum (2020-05-14)](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/266/HMDAThresholdsMortgageTransferComplianceGuidanceInfoMemo.pdf)
  - [FCA Informational Memorandum on ATR and QM (2013-03-08)](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/15/IM-ATRQM_RegZ_08March2013.pdf)
  - [FCA Informational Memorandum (2021-05-27)](https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/280/LimitedEngProficiency-ATRQM-FDCPA-AnnualThresholdAdjustmentsInfoMemo.pdf)

## OI-09: Items marked [U]

- Question: Confirmation of each item that the specification marks [U].
- Answer: The proof of concept uses the values of this file for the annual thresholds, the lending limit base and the YBS tests. For the other items it builds the text of the specification as it is. Compliance confirms each one before sign-off.
- Basis: No published example was looked for. No research was done.

## OI-10: Regimes that the specification set aside

- Question: Which of these regimes apply?
- Answer: None is built. OFAC screening, the SAFE Act, RESPA servicing and escrow, the Military Lending Act, the SCRA and state law stay out of scope. Counsel confirms which apply.
- Basis: Specification, "Scope limitations". No published example was looked for. No research was done.

## OI-11: CECL and Call Report data dictionaries

- Question: What data dictionaries are needed?
- Answer: The attributes exist in the catalog. No report is built. The reporting specifications of the funding bank and of the FCA are needed.
- Basis: Specification Part III. No published example was looked for. No research was done.

## OI-12: Approval for a smaller amount

- Question: Is approval for less than the requested amount an adverse credit decision and a Reg B counteroffer?
- Answer: Yes on both. Send one combined notice: the counteroffer, the Reg B adverse action content and the FCA credit review committee rights.
- Basis: The texts of the regulations are explicit. No association notice text that mentions a reduced amount was found. Confidence: high.
- Sources:
  - [12 CFR 617.7000](https://www.law.cornell.edu/cfr/text/12/617.7000)
  - [FCA Borrower rights FAQs](https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights)
  - [FCA Examination Manual EM-33.2](https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/33.2.pdf)
  - [CFPB Regulation B 1002.2](https://www.consumerfinance.gov/rules-policy/regulations/1002/2/)
  - [CFPB Regulation B interpretation of 1002.9](https://www.consumerfinance.gov/rules-policy/regulations/1002/interp-9/)

## OI-13: Agency in the ECOA notice

- Question: Which agency does the ECOA notice name?
- Answer: The Farm Credit Administration, Office of Congressional and Public Affairs, 1501 Farm Credit Drive, McLean, VA 22102-5090.
- Basis: Reg B Appendix A. Two real FCS institutions publish this block. Use the current 1002.9(b)(1) wording. Confidence: high.
- Sources:
  - [CFPB Regulation B Appendix A](https://www.consumerfinance.gov/rules-policy/regulations/1002/a/)
  - [Equal Credit Opportunity page of a real association](https://www.capitalfarmcredit.com/equal-credit-opportunity-lender/)
  - [Equal Credit Opportunity page of a real FCS bank](https://agfirst.com/equal-credit-opportunity)

## OI-14: Retention periods

- Question: How long are the records kept?
- Answer: Credit review committee files: 7 years after final disposition. Application and decision records: 25 months for consumer credit and 12 months for business credit as a floor, with a system default of 7 years. Appraisal records: life of loan plus 3 years. Origination snapshot: life of loan plus 7 years. HMDA register: at least 3 years. Flood notice receipt: while the institution owns the loan.
- Basis: The 7-year figures are institution choices. No published example was found for them. Confidence: low-medium.
- Review needed: counsel sets the schedule with state law and the statute of limitations.
- Sources:
  - [12 CFR 617.7315](https://www.law.cornell.edu/cfr/text/12/617.7315)
  - [CFPB Regulation B 1002.12](https://www.consumerfinance.gov/rules-policy/regulations/1002/12/)
  - [CFPB Regulation Z 1026.25](https://www.consumerfinance.gov/rules-policy/regulations/1026/25/)
  - [CFPB Regulation C 1003.5](https://www.consumerfinance.gov/rules-policy/regulations/1003/5/)
  - [Interagency flood Questions and Answers, 87 FR 32826](https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm)

## P-1: Borrower stock

- Question: What is the stock or participation certificate requirement?
- Answer: The lesser of 2 percent of the loan amount or 1,000 USD, bought when the loan is made. Loans sold within 180 days need no purchase.
- Basis: Modelled on real association reports. Confidence: high.
- Sources:
  - [Annual report of a real association (2025)](https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf)
  - [Annual report of a real association (2025)](https://www.farmcrediteast.com/-/media/farm-credit-east/financial-highlights/2025/Farm-Credit-East-2025-Annual-Report.ashx)

## P-2: Chartered territory

- Question: What is the chartered territory?
- Answer: 25 contiguous counties in central Iowa (invented). Real associations have 79 to 99 counties.
- Basis: Real models, reduced to keep the data small. Confidence: high as a model.
- Sources:
  - [Annual report of a real association (2025)](https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf)
  - [Q1 2026 financial report of a real association](https://texasfarmcredit.com/wp-content/uploads/2026/05/TFC-Q1-2026-Financial-Report.pdf)
  - [Annual report of a real association (2025)](https://www.farmcrediteast.com/-/media/farm-credit-east/financial-highlights/2025/Farm-Credit-East-2025-Annual-Report.ashx)
  - [U.S. Census Bureau, 2020 county codes](https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt)

## P-3: Loans outstanding and lending limit base

- Question: What are the loans outstanding and the lending limit base?
- Answer: Loans outstanding: 1,670,000,000 USD. Lending limit base: 200,000,000 USD as of 2027-02-28.
- Basis: The base is an estimate in a defensible range of 190 to 290 million USD. The value equals the base of acceptance test AT-12. Confidence: medium.
- Review needed: verify 12 CFR 614.4352 and the 15 percent limit. The research did not fetch it.
- Sources:
  - [12 CFR 614.4351](https://www.law.cornell.edu/cfr/text/12/614.4351)
  - [Annual report of a real association (2025)](https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf)
  - [Q1 2026 financial report of a real association](https://texasfarmcredit.com/wp-content/uploads/2026/05/TFC-Q1-2026-Financial-Report.pdf)

## P-4: Differential interest rates

- Question: Does the institution offer differential rates (12 CFR 617.7200)?
- Answer: Yes. Each borrower gets notice of the right to request an interest-rate review no later than closing.
- Basis: No published association notice wording was found. Confidence: medium.
- Review needed: compliance approves the notice text.
- Sources:
  - [12 CFR 617.7200](https://www.law.cornell.edu/cfr/text/12/617.7200)

## P-5: YBS definitions

- Question: What are the young, beginning and small tests?
- Answer: Young: 35 years old or younger. Beginning: 10 years or less of experience. Small: under 350,000 USD gross cash farm income. Effective 2024-01-01.
- Basis: FCA guidance. Confidence: high.
- Sources:
  - [FCA Bookletter BL-040 (Revised)](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf)
  - [FCA YBS examination FAQs](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)
  - [Annual report of a real association (2025)](https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf)

## P-6: Annually adjusted figures

- Question: What are the annual figures?
- Answer: Conforming limit: 832,750 USD for 2026 and 855,400 USD for 2027. HPML appraisal exemption: 34,200 USD for 2026 and 35,500 USD for 2027. NFIP limits: 250,000 USD (one to four family building), 500,000 USD (other residential building), 500,000 USD (non-residential building). HMDA: 25 closed-end loans and 200 open-end lines. The federal holidays are in `holidays.csv`. No figure for 2028 was published on 2026-12-04, so the tables have no 2028 row.
- Basis: The 2026 conforming limit is derived from the 2027 release (855,400 less 22,650). The 2026 release was not read. The 2026 and 2028 holiday dates are calculated from the statute rule, not read from a list. Confidence: high.
- Review needed: read the 2026 FHFA release. Load the 2028 figures when published.
- Sources:
  - [FHFA, conforming loan limit for 2027](https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-for-2027)
  - [HPML appraisal exemption threshold for 2026](https://public-inspection.federalregister.gov/2025-22875.pdf)
  - [HPML appraisal exemption threshold for 2027](https://public-inspection.federalregister.gov/2026-24344.pdf)
  - [FEMA 44 CFR 61.6](https://www.law.cornell.edu/cfr/text/44/61.6)
  - [CFPB Regulation C 1003.2](https://www.consumerfinance.gov/rules-policy/regulations/1003/2/)
  - [5 U.S.C. 6103](https://www.law.cornell.edu/uscode/text/5/6103)
  - [OPM, Federal Holidays 2027](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/#url=2027)

## P-7: Credit review committee

- Question: What is the committee composition and process?
- Answer: Three members chosen by the board, with at least one farmer-elected director. The decision maker of the reviewed loan is excluded. The applicant asks within 30 days. The institution gives 15 days of notice of the meeting. The committee decides within 30 days after the meeting.
- Basis: Regulatory rules are firm. The size and the form names are institution choices; no published form names were found. Confidence: high on rules, low on size and names.
- Review needed: verify the text of 12 U.S.C. 2202 (majority not involved in the decision).
- Sources:
  - [12 CFR 617.7305](https://www.law.cornell.edu/cfr/text/12/617.7305)
  - [12 CFR 617.7310](https://www.law.cornell.edu/cfr/text/12/617.7310)
  - [FCA Borrower rights FAQs](https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights)

## P-8: Delegated lending authority

- Question: What is the delegated lending authority table?
- Answer: A table by total customer attributed commitment and risk rating. The dollar tiers are invented for illustration.
- Basis: No published association table was found. Confidence: medium for the structure, low for the figures.
- Sources:
  - [FCA Examination Manual EM-22.3](https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/22.3.pdf)

## P-9: Internal hold limit

- Question: Is there an internal hold limit below the legal lending limit?
- Answer: Yes. A warning at 10 percent of the lending limit base.
- Basis: Project choice. No published example found.

## P-10: Deadline warning

- Question: How many days before a legal deadline does the system warn?
- Answer: 5 calendar days.
- Basis: Project choice. No published example found.

## P-11: Rural home loans outstanding

- Question: What is the amount of rural home loans outstanding?
- Answer: 83,500,000 USD (5 percent of the loans outstanding).
- Basis: Invented. No published example was looked for.

## P-12: Legal entity identifier

- Question: What is the legal entity identifier?
- Answer: An invented text, `DEMO00FARMCREDIT0000`. It is not a valid identifier.
- Basis: A real identifier belongs to a real institution. No published example applies.

## P-13: Job roles and system roles

- Question: Which job roles use the product, and who may call which operation?
- Answer: A system role is the code that an operation checks. The codes that existed do not change. `data/reference/roles.csv` holds each role, its label and its read-only mark.

| Job role | System role | Label on screens |
| --- | --- | --- |
| Financial Services Officer: owns the relationship with the customer | `loan_officer` | Loan Officer |
| Customer Service Representative: enters data, makes documents, calls the customer for missing items | `customer_service_rep` | Customer Service Representative |
| Credit Analyst: analyses the credit and writes the credit narrative | `underwriter` | Credit Analyst |
| Appraiser: values the property | `appraiser` | Appraiser |
| Compliance Specialist: monitors compliance for the lender | `compliance` | Compliance Specialist |
| Examiner: audits | `examiner` (reads only) | Examiner |
| Approver | `approver` | Approver |
| Closer | `closer` | Closer |
| Funding Authorizer | `funding_authorizer` | Funding Authorizer |
| Funding Releaser | `funding_releaser` | Funding Releaser |
| Administrator | `administrator` | Administrator |

- Rules:
  - Each operation that changes data refuses the examiner. The one exception is a later feedback operation.
  - The examiner does not read the values of the monitoring information (MI-2). The examiner reads the access log.
  - The appraiser reads the collateral, the property address and the valuation order. The appraiser does not read the amount of the credit request, the pricing or the decision (12 CFR 614.4250(a)(7)).
  - Each operation that changes data names its roles. The roles of specification section 7.4 stay. The customer service representative is added to the acts of data entry and of notice delivery.
  - Only the loan officer prices a credit request, marks an application complete and records a condition event.
- Basis: The owner chose it for the demonstration. No published example applies.

## P-14: Credit bureau of the demonstration

- Question: Where does a credit report come from?
- Answer: A simulator in the product. The product has no connection to a real consumer reporting agency.
  - Name: Dewey, Scorem & Howe Credit Bureau. Address: `1 Algorithm Way, Nowhere, IA 50000`. Telephone: `515-555-0100`. Each one is a parameter. The name is fictional. Each screen and notice that prints it adds "(fictional)".
  - Score name: `DSH Score`, model version `1.0`. Range: 300 to 850.
  - The score comes from the tax ID of the party. If the last three digits are a number from 300 to 850, that number is the score. If not, the score is 300 plus the remainder of the last four digits divided by 551.
  - The key factors come from a fixed table by score band: four factors for a score below 740, two for 740 or more.
  - The simulator gives a report only for an individual with a tax ID. It refuses a legal entity.
  - The user gives the permissible purpose. The report has the source `third_party`.
- Basis: The owner chose it for the demonstration. No published example applies.

## P-15: Scored decision

- Question: Which loans does the institution score, and who decides?
- Answer: The institution scores small loans. An analyst analyses each other loan.

| Parameter | Value |
| --- | --- |
| `scorecard_enabled` | `true` |
| `scorecard_max_amount` | `250000.00` |
| `scorecard_approve_min_score` | `720` |
| `scorecard_refer_min_score` | `660` |

- Rules:
  - A request over the maximum amount is not scored. A score of 720 or more recommends `approve`. A score from 660 to 719 gives `refer`. A lower score gives `decline`.
  - The scorecard gives only a recommendation. A user with delegated authority records the decision (IC-1).
  - A decision has the basis `scored` or `judgmental`. A `scored` decision is equal to the recommendation, and each borrower who is an individual has a score. Each other decision is `judgmental`.
  - The result `refer` sends the request to the analyst.
  - A `scored` decision uses the credit report (AR-17, AR-18).
  - The reasons of a scored denial are the key factors of the score, as codes of `DenialReason` (specification section 3.11).
  - A `judgmental` decision has a credit narrative (requirement 042). The screens show when it is absent. It is not a gate.
- Basis: The owner chose it for the demonstration. No published example applies.

## P-16: Compliance marks

- Question: How does the dashboard show the state of each regime of an application?
- Answer: One mark for each regime. A regime is a group of rules of one regulation. A mark has a shape, a color and a text.

| Mark | Shape and color | Text | When |
| --- | --- | --- | --- |
| `out_of_compliance` | red square | Out of compliance | A legal deadline (class M) of the regime is `missed`, or the application went past the milestone of a gate while a condition of the regime was not met. |
| `attention` | yellow triangle | Attention | No mark above applies, and a rule has no determination or is `indeterminate`, or an open legal deadline is due in `deadline_warning_lead_days` days or less, or an override waits for approval. |
| `in_compliance` | green circle | In compliance | The regime applies, and no mark above applies. |
| `not_applicable` | grey dash | Does not apply | Each rule of the regime says that the regime does not apply. |

| Regime ID | Label | Rules | Deadlines |
| --- | --- | --- | --- |
| `reg_z_trid` | Truth in Lending and TRID (Regulation Z) | AR-03, AR-04 | DL-01 to DL-07b |
| `hpml` | Higher-priced mortgage loan | AR-05 | DL-15, DL-16, DL-17 |
| `ecoa` | Equal credit opportunity (Regulation B) | AR-06, AR-07 | DL-08 to DL-14b |
| `hmda` | Home mortgage disclosure (Regulation C) | AR-08 | DL-31, DL-32 |
| `fcra` | Fair credit reporting | AR-17, AR-18 | DL-30 |
| `flood` | Flood insurance | AR-16 | DL-26 to DL-29 |
| `fca_borrower_rights` | FCA disclosure and borrower rights | AR-09 | DL-18 to DL-25 |
| `fca_eligibility` | Eligibility and scope of financing | AR-10, AR-11 | none |
| `territory` | Chartered territory | AR-12 | DL-33 |
| `collateral_evaluation` | Collateral evaluation | AR-13 | none |
| `lending_limit` | Lending limit | AR-15 | DL-34 |
| `ybs` | Young, beginning and small farmers | AR-14 | none |
| `hvcre` | High volatility commercial real estate | AR-19 | none |

- Rules:
  - The worst mark wins: red, then yellow, then green.
  - An `indeterminate` outcome is never green and never "Does not apply" (DT-1).
  - Each mark has its reasons, with the rule or the deadline and the citation.
  - AR-01 and AR-02 have no column. Each other rule reads them.
- Basis: The owner chose it for the demonstration. No published example applies.
