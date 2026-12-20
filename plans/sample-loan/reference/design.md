# Design of the sample loan

This file holds the facts of the sample loan and the decisions of the plan. Each person and each address is invented.

## Source

The source is the Compliance repository (`dullroar/compliance_poc`), files `sample_loan.json` and `sample_loan_narrative.md`, at commit `13a272e`. The case is `TEST-2024-001`. The loan is `LN-2024-001`.

Narrative link for documents: <https://github.com/dullroar/compliance_poc/blob/master/sample_loan_narrative.md>

## Facts to keep

| Fact | Value in the source | Value in this product |
| --- | --- | --- |
| Borrowers | John and Mary Smith, joint application | Two individuals, `John Smith` and `Mary Smith`. Each signs the note with primary liability. |
| Age of the first borrower | 34 | Date of birth 1992-08-14 |
| Years of farming | 4 | `year_began_farming` 2023 |
| Gross farm sales of the last year | 185000 | Gross cash farm income 185000.00 for 2026 |
| Loan amount | 425000 | 425000.00 |
| Purpose | Purchase | Purchase of a farm with a home |
| Note rate | 7.85, fixed | 7.850, fixed |
| Term | 360 months | 360 months, monthly payments |
| Lien | First | First |
| Property | Farm with a home, 240 acres | Farm real estate with one home, 240 acres |
| Home | One family, built on the site, principal residence | The same |
| Value | 590000 as is | 590000.00 as is, by an appraisal |
| Flood zone | AE. Only the home is in the special flood hazard area. | The same |
| Lender | Demonstration Farm Credit, ACA | The same name (parameter `institution_name`) |

## Facts that differ, and why

| Fact | Source | This product | Reason |
| --- | --- | --- | --- |
| Dates | 2024-03-15 to 2024-05-01 | 2026-12-30 to 2027-03-19 | The demonstration date is 2027-03-03. The table of average prime offer rates starts on 2027-02-22. |
| Stage | Originated and closed | In the closing stage on the demonstration date | The owner wants the loan in flight, so that each role has work to show. |
| Place | Shelby County, Illinois | Hardin County, Iowa (`19083`) | The chartered territory of the demonstration lender is in Iowa. |
| Annual percentage rate | 8.12, with a prime offer rate of 6.86 | The product calculates it. The prime offer rate is 6.520. | The rate tables differ. The loan stays below the limit of a higher-priced mortgage loan in the two products. |
| Numbers | Case `TEST-2024-001`, loan `LN-2024-001` | Application `A-2026-0002` | Each product gives its own numbers. |

## Decisions

- **D-1 Number.** The application is received on 2026-12-30. The product gives the number `A-2026-0002`, because numbers start again each year and the seed `s08-hvcre-facility` has the first number of 2026. No number of 2027 changes. A new application of 2027 in the middle of the portfolio changes the number of each later application, and the walks, the job aids and the tests name those numbers.
- **D-2 Story.** The Smiths ask for the loan on 2026-12-30 before they have a property. The lender sends a notice of incompleteness. The purchase contract and the other items arrive on 2027-02-22. The Loan Estimate goes out, the valuation and the flood determination follow, an approver approves the loan on 2027-03-01, and the Smiths accept the commitment on 2027-03-02. The expected closing date is 2027-03-19.
- **D-3 State on the demonstration date.** The application is approved and accepted, and it waits for closing. One condition or more before closing is open. The flood insurance policy is the preferred open condition. No legal deadline of the application is late on the demonstration date.
- **D-4 Purpose.** The proceeds have two parts: the home and its site (personal, family or household) and the farm land (agricultural). A documented primary purpose analysis concludes `consumer`, because the Smiths will live in the home. Thus the consumer rules apply, as in the narrative. The scope of the young, beginning and small farmer rule comes from the lending authority and the reporting basis, not from the purpose.
- **D-5 Fallback.** If the rules do not give a consistent consumer file for a farm property, use one purpose (`agricultural`) and the product `term_real_estate`, and record the difference in step `01-portfolio`. Do not change a rule to get a result.
- **D-6 Images.** The tool stores the images of the walk `sample-loan` in `docs/job-aids/images/sample-loan/`. The job aids and `SAMPLE_LOAN.md` name these images. The help pages of the product serve this folder, and `capture_screens.py --check` proves that each image has a walk and a job aid. A second copy in another folder can go out of date, so there is none in this repository.
- **D-7 Users.** Olivia Oakridge is the loan officer. Cora Sorrel is the customer service representative. Use the demonstration users of the other portfolio files for the other roles.

## What each role shows

| Role | Screen |
| --- | --- |
| Customer service representative | The application with its parties and the sent notices |
| Loan officer | The application page with the compliance marks, and the conditions before closing |
| Credit analyst | The decision page with the standards and the credit narrative |
| Appraiser | The completed valuation on the appraiser desk |
| Compliance specialist | The compliance file and one determination (flood or young, beginning and small farmer) |
| Examiner | The events of the application and the lineage of one determination |
| Approver | The recorded decision |
| Closer | The closing check with the open condition |
- **D-8 Two collateral records.** The property has two collateral records: the home site (`dwelling_1_4`, 5 acres, one unit) and the farm land (`farm_real_estate`, 235 acres, no structure). The rules for ability to repay, settlement procedures and military lending know a home only as `dwelling_1_4`. The appraisals are 325000.00 and 265000.00, and their sum is 590000.00. The proceeds are 325000.00 for the home and 100000.00 for the land.
- **D-9 Open question on purpose.** The rule AR-08 stays `indeterminate`, because the primary agricultural use of the home site is not on file. This is the open HMDA question of the narrative. It is one of the blockers of the closing check.
