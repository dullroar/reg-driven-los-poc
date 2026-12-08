# Glossary and job aids (step `r03-glossary-and-aids`)

## Status

The job aid repairs 1 to 6 are done. The glossary is **not** changed. Point 7 is not complete.

## Why the glossary is not changed

`docs/glossary.md` is made from `data/reference/terms.csv`. The test
`test_the_glossary_of_the_repository_is_equal_to_the_csv_and_clean` fails when they differ.
`data/reference/terms.csv` is not in `touches` of this step.
A second table in the glossary would pass the test, but it would go around the rule of one source. The step did not do that.

The gate of this step does not examine which terms the glossary holds. A gate that passes does not show that the glossary is complete.

## What must happen

1. Add `data/reference/terms.csv` to `touches` of this step.
2. Add the rows of "Draft terms" to that CSV. The column `definition` takes "Meaning". The column `do_not_use` is empty. In the column `kind`, write `technical name` as `technical_name`.
3. Run `python3 scripts/check_terms.py --write-glossary`.
4. Run `python3 scripts/check_terms.py --glossary`.
5. Examine the rows under "Rows to confirm".
6. Complete point 7: read each job aid and each screen for words that the glossary does not hold.

## Draft terms

These terms are in the glossary now and need no row: APOR, compensating control, EIR, intent to proceed, lien position, TRID, ULI.

| Term | Meaning | Kind |
| --- | --- | --- |
| USPAP | Uniform Standards of Professional Appraisal Practice: the standards for the work of an appraiser. | abbreviation |
| LTV | Loan-to-value: the loan amount as a percent of the value of the collateral. | abbreviation |
| debt service coverage | The income that is available to pay debt, divided by the debt payments. | term |
| NFIP | National Flood Insurance Program. | abbreviation |
| SFHA | Special flood hazard area. | abbreviation |
| SFHDF | Standard Flood Hazard Determination Form: the standard form that records if a building is in a special flood hazard area. | abbreviation |
| BD-G | General business day: a day on which the offices of the institution are open to the public for substantially all business, as 12 CFR 1026.2(a)(6) defines it. | abbreviation |
| BD-P | Precise business day: each calendar day but Sundays and the legal public holidays. Saturdays count. 12 CFR 1026.2(a)(6). | abbreviation |
| CD | Calendar days. | abbreviation |
| CD-1 | The rule for an exception to an underwriting standard, 12 CFR 614.4150(i). | technical name |
| Regulation B | The rule on equal credit opportunity, 12 CFR Part 1002. | technical name |
| Reg B | Regulation B. | abbreviation |
| Regulation C | The rule on home mortgage disclosure, 12 CFR Part 1003. | technical name |
| Regulation Z | The rule on truth in lending, 12 CFR Part 1026. | technical name |
| Reg Z | Regulation Z. | abbreviation |
| LEI | Legal entity identifier: the number that names the lender in HMDA data. | abbreviation |
| CECL | Current expected credit losses: the accounting method for the loss that the lender expects on loans. | abbreviation |
| CECL segment | The group of loans in which the booked loan is put for CECL. | term |
| Call Report | The periodic report of condition and income that a lender sends to its regulator. The booking page records the category of the loan in it. | technical name |
| rate spread | The annual percentage rate minus the APOR. | term |
| DT-1 | The rule for an outcome that is not determined: the product treats it as the most restrictive outcome for a gate. | technical name |
| Regime A | Outcome of AR-06 for consumer credit: written notice of action within 30 days, with reasons or the right to get them. This is not the "regime" of a compliance mark. | technical name |
| Regime B | Outcome of AR-06 for business or agricultural credit with gross revenue of 1 million USD or less: the same 30 days. This is not the "regime" of a compliance mark. | technical name |
| Regime C | Outcome of AR-06 for business or agricultural credit with revenue over 1 million USD: notice within a reasonable time. Regime C is not Regulation C. | technical name |
| In compliance | The compliance mark that shows that the product finds no problem in the regime. | term |
| Attention | The compliance mark that shows that a person must look. | term |
| Out of compliance | The compliance mark that shows that a duty of the regime is not met. | term |
| Does not apply | The compliance mark that shows that the rules of the regime do not apply. | term |
| Not determined | The outcome when the product cannot decide, for example because a fact is missing. | term |
| indeterminate | The code of the outcome "Not determined". | technical name |
| to verify | Words in the columns of the regulator and the receiver: the specification does not say who this is. | term |
| Legal requirement | The class of a field or a deadline that a regulation demands. | term |
| Election | The class of a field that is there because the institution chose an option. | term |
| requirement number | The number in brackets next to a field. It names the requirement of the specification, for example "Requirement 151". | term |
| Mark (parameter) | The column that shows how sure the value of a parameter is. | term |
| Checked in the regulation | A parameter mark: the value was compared with the text of the regulation. | term |
| Choice of the project | A parameter mark: the project chose the value. | term |
| Decision (parameter) | The column that names the decision of the institution behind a parameter. | term |
| collateral link | The record that joins one collateral to one credit request. | term |
| duty pair | Two duties that one person must not do on the same application, for example order a valuation and decide (IC-2). | term |
| relied-on valuation | The valuation that a person chose as the basis of the decision. | term |
| decision basis | The record of what a decision rests on: the scorecard or the analysis of a person. | term |
| value basis | The condition of the property that a value is for: "As is", "As completed" or "As stabilized". | term |
| As is | The value of the property in its condition now. | term |
| As completed | The value of the property after the planned work is complete. | term |
| As stabilized | The value of the property when its income is at the expected normal level. | term |
| sales comparison approach | A method of valuation that compares the property with sales of similar properties. | term |
| income approach | A method of valuation that uses the income that the property can earn. | term |
| cost approach | A method of valuation that uses the cost to build the property again, less its loss of value, plus the land. | term |
| credential | The licence or certificate of an evaluator. | term |
| credential issuer | The body that gave the credential. | term |
| Qualified internal | A kind of evaluator: a qualified person of the institution. | term |
| legal description | The words that identify a property in the land records. | term |
| dwelling units | The number of homes in a structure. | term |
| construction method | How a home is built, for example "Site built". | term |
| target value | A value that a person wants the valuation to reach. An evaluator must not get it. | term |
| designated loan | A loan secured by a building in a special flood hazard area where flood insurance is available, as the flood rules define it. | term |
| mortgagee clause | The words in an insurance policy that name the lender who is paid for a loss. | term |
| private policy basis | The recorded reason to accept a flood policy that is not an NFIP policy. | term |
| accrual basis | The count of days that the product uses to calculate interest, for example "Actual over 365". | term |
| general ledger account | The account of the accounting system in which the loan is booked. | term |
| risk weight | The percent of the loan amount that counts in the capital calculation. | term |
| Funded | The status of an application after a disbursement is released. | term |
| escalation task | A task that the product makes when work needs the attention of a second person. | term |
| closed as incomplete | The status of an application that the lender closed because items stayed missing. | term |
| payee verification | The record of how the user made sure that the payee is correct. | term |
| underwriting standard | A test of credit quality that the institution sets, with a threshold. | term |
| measured value | The value of an underwriting standard for this credit request. | term |
| threshold | The limit that a measured value is compared with. | term |
| existing exposure | The amount that the borrower and related borrowers owe or can draw now. | term |
| eligibility class | The group of eligible borrower and purpose that AR-10 gives under 12 CFR Part 613. | term |
| scope of financing | The test of how much and for what purpose the institution can lend to a borrower (AR-11). | term |
| notice recipient of the application | The party that gets the notices of the application. | term |
| respond by | The date by which the applicant must send the missing items. | term |
| cure days | The number of days that the applicant gets to supply the missing items. | term |
| data snapshot | The stored values that a sent notice used. | term |
| template version | The version of the text pattern of a notice. | term |
| fingerprint of the text | The SHA-256 code of a notice text. | term |
| tolerance bucket | The group of a fee that sets how much the final charge can be more than the estimate. | term |
| rule version | The version of the rule that made a determination. | term |
| evaluated at | The time when the rule made the determination. | term |
| older versions | The earlier determinations of the same rule for the same subject. | term |
| trigger event | The event that starts a deadline. | term |
| met by | The column that shows what satisfied a legal deadline. | term |
| risk rating scale | The grades of the risk rating. A higher number is a weaker credit. | term |

## Rows to confirm

The step did not check each of these meanings against the specification or the code. Examine them before they go in the glossary:

- USPAP, LTV, debt service coverage, NFIP, LEI.
- CECL, Call Report, risk weight.
- Election, Decision (parameter), decision basis.
- The value bases, the approaches, Qualified internal, target value.
- Private policy basis, Funded, escalation task, closed as incomplete.
- Existing exposure, scope of financing, cure days, tolerance bucket, met by.

Also check the screens for each other abbreviation. This search was not completed.

## Job aid changes

| Job aid | Change | Walk |
| --- | --- | --- |
| Other Roles | How to change the user (**Sign out**). | |
| Other Roles | "Select the check box **Lien position confirmed**". | |
| Other Roles | New steps set the clock back to 2027-03-03. | Changed |
| Other Roles | The parameter task starts with "Start as Adrian Aldridge" and has the field **Source**. | Changed |
| Compliance Specialist | Path of the Administrator to the parameter; the field **Source**. | Changed |
| Customer Service Representative | A legal entity has the link **Credit report**, which records a report by hand. Words for DT-1. | |
| Loan Officer | Where the receipt form is and how to get back to it. | |
| Loan Officer | The conditions task uses the open row DL-28. A table matches each row to its choice. | Changed |
| Examiner | "Notice received" lines; **Preview** changes nothing; the final status message; where to read a regulation. | |
| Credit Analyst | Who records the missing fact of A-2027-0021; what the exposure in the authority message is. | |
