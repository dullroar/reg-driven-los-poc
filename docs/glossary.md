# Glossary

This glossary gives one term for one thing. Use these terms on screens, in job aids, in help texts and in reports.

## How to read the table

- **Term** is the word or phrase to use.
- **Meaning** says what the term means in this product.
- **Do not use** shows words that the term replaces. Use the term instead.
- **Kind** is term, role, abbreviation or technical name.

Roles have the labels that the screens show. Many Farm Credit institutions use the name Financial Services Officer (FSO) for the Loan Officer.

A word in the column "Do not use" can have a second, correct meaning, for example in "data file". The list of these exceptions is in `data/reference/terms.csv`.

An ID of the specification, for example AR-05 or DL-01, is a technical name. It stays as it is.

The data of the demonstration is fictional. Nothing here is legal advice.

## How to change the glossary

1. Change `data/reference/terms.csv`.
2. Run `python3 scripts/check_terms.py --write-glossary`.
3. Run `python3 scripts/check_terms.py --glossary`.

## Terms

| Term | Meaning | Do not use | Kind |
| --- | --- | --- | --- |
| ACA | Agricultural Credit Association: a kind of lender in the Farm Credit System. |  | abbreviation |
| access log | The record of each person who read or tried to read the monitoring information. |  | term |
| accrual basis | The count of days that the interest calculation uses, for example "Actual over 365". |  | term |
| ADC | Acquisition, development and construction: financing that the HVCRE rule examines. |  | abbreviation |
| Administrator | The role that manages users, parameters, delegated authority and the demonstration clock. |  | role |
| adverse action | A refusal of credit, or a change of terms that the applicant did not ask for, as Regulation B defines it. |  | term |
| affiliated business disclosure | The statement about a settlement provider's relationship to the referring firm and its estimated charges. |  | term |
| annual percentage rate | The yearly cost of the credit as a percent, which includes certain charges, as Regulation Z defines it. |  | term |
| API | Application programming interface: the way for a program to use the product without the screens. |  | abbreviation |
| APOR | Average prime offer rate: a published rate that the HPML test compares with the annual percentage rate. |  | abbreviation |
| application | The record of one request for credit, from the first contact to the final action. | `file`, `files`, `deal`, `deals`, `case`, `cases` | term |
| application number | The number of an application that a person can read, for example "A-2027-0012". |  | term |
| appraisal | A valuation by an appraiser who has a state licence or certificate. |  | term |
| Appraiser | The role that values a property. |  | role |
| Approver | The role that approves an act within its delegated authority. |  | role |
| APR | Annual percentage rate. |  | abbreviation |
| As completed | A value basis: the value of the property after the planned work is complete. |  | term |
| As is | A value basis: the value of the property in its condition now. |  | term |
| As stabilized | A value basis: the value of the property when its income is at the expected normal level. |  | term |
| Attention | The compliance mark that shows that a person must look. For example, an outcome is not determined or a legal deadline is near. |  | term |
| AVM | Automated valuation model: a computer model that estimates the value of a property. |  | abbreviation |
| BD-G | General business day: a day on which the offices of the institution are open to the public for substantially all business (12 CFR 1026.2(a)(6)). |  | abbreviation |
| BD-P | Precise business day: each calendar day but Sundays and the legal public holidays. Saturdays count (12 CFR 1026.2(a)(6)). The screens show "Specific business days". |  | abbreviation |
| booking | The act that records a closed credit request as a loan. |  | term |
| Call Report | The periodic report of condition and income that a lender sends to its regulator. The product records the loan category but makes no Call Report. |  | technical name |
| CD | Calendar days. In the notice ID N-08-CD, CD means Closing Disclosure. |  | abbreviation |
| CD-1 | The rule that each loan has a record that it meets the underwriting standards, or of the compensating factors (12 CFR 614.4150(i)). |  | technical name |
| CECL | Current expected credit losses: the accounting method for the loss that the lender expects on loans. |  | abbreviation |
| CECL segment | The group in which a booked loan is put for CECL. The product records it and does not calculate the loss. |  | term |
| CFR | Code of Federal Regulations: the collection of the rules of the United States agencies. |  | abbreviation |
| chartered territory | The states and counties in which the charter permits the institution to lend. |  | term |
| Checked in the regulation | A parameter mark: the value was compared with the text of the regulation. |  | term |
| Choice of the project | A parameter mark: the project chose the value. |  | term |
| citation | The place in a regulation, for example "12 CFR 1026.19(e)". | `spec`, `reference`, `references` | term |
| closed as incomplete | The status of an application that the daily job closed after the period to supply missing items ended. |  | term |
| Closer | The role that closes and books loans. |  | role |
| Closing Disclosure | The notice that gives the final terms and costs of the credit before the loan closes. |  | technical name |
| collateral | Property that secures a loan. |  | term |
| collateral link | The record that joins one collateral to one credit request. |  | term |
| commitment | The written offer of the institution to lend on stated terms for a stated time. |  | term |
| compensating control | An approved extra check that is used when one person must do two duties that are usually apart. |  | term |
| compensating factors | Facts that support credit when a standard is not met. |  | term |
| compliance file | The page that shows the rules, facts, deadlines and notices of one application. |  | term |
| compliance mark | The shape, colour and text that show the compliance of one regime of one application. |  | term |
| Compliance Specialist | The role that monitors compliance for the lender. |  | role |
| condition before closing | A thing that must be true before the loan closes. | `stip`, `stips`, `stipulation`, `stipulations` | term |
| construction method | How a home is built: "Site built" or "Manufactured". |  | term |
| consummation | The time when the borrower becomes legally bound to the credit. |  | term |
| cost approach | A method of valuation that uses the cost to build the property again, less its loss of value, plus the land. |  | term |
| counteroffer | An offer of credit on terms that differ from the terms that the applicant asked for. |  | term |
| credential | What qualifies an evaluator: a state certificate, a state licence or a qualified internal position. |  | term |
| credential issuer | The one of the United States that gave the credential, as a postal abbreviation, for example "IA". |  | term |
| Credit Analyst | The role that analyses the credit and writes the credit narrative. | `underwriter`, `underwriters` | role |
| credit narrative | The text of the Credit Analyst that supports a decision. | `memo`, `memos`, `write-up`, `write-ups` | term |
| credit report | A report on the credit history of a person from a credit bureau. The bureau of the demonstration is fictional. |  | term |
| credit request | One loan that an application asks for. An application has one or more. | `request`, `requests` | term |
| credit review | The right of an applicant to ask a committee to look again at a refusal or a reduced loan. |  | term |
| credit score | A number that a model gives to show how probable it is that a person repays. |  | term |
| CSR | Customer Service Representative. |  | abbreviation |
| CSV | Comma-separated values: a simple form for a table in a text document. |  | technical name |
| cure days | The number of calendar days after a notice of incompleteness in which the applicant can supply the missing items. |  | term |
| Customer Service Representative | The role that enters the data, makes the documents and calls about missing items. |  | role |
| daily job | The task of the product that runs one time each day to update deadlines and statuses. |  | term |
| data snapshot | The stored values that a sent notice used. |  | term |
| debt service coverage | A measure of repayment capacity: the income that is available to pay debt, divided by the debt payments. The product does not calculate it. |  | term |
| Decision (parameter) | The column that gives the ID of the institution decision behind a parameter value, for example "P-3". |  | term |
| decision basis | The record of what a credit decision rests on: "Scored" (equal to the scorecard) or "Judgmental" (a person analyzed the credit). |  | term |
| delegated authority | The power to approve credit that the institution gives to a role or a person, with limits. |  | term |
| demonstration clock | The date and time that the product uses in the demonstration. An Administrator can change it. |  | term |
| Derived | The class of a value that a rule calculates from other facts. No person enters it. |  | term |
| designated loan | A loan with a building in a special flood hazard area, in a community where NFIP insurance is available (12 CFR 614.4925 to 614.4955). |  | term |
| determination | The stored record of what one rule decided for one subject. | `result`, `results`, `finding`, `findings` | term |
| disbursement | A payment of loan money. |  | term |
| disclosure | A notice that gives the terms of the credit: Loan Estimate, Closing Disclosure, effective interest rate disclosure. |  | term |
| Does not apply | The compliance mark that shows that the rules of the regime do not apply. |  | term |
| DT-1 | The rule that a gate treats an outcome that is not determined as the most restrictive outcome. |  | technical name |
| duty pair | Two duties that one person must not do on the same application, for example order a valuation and decide (IC-2). |  | term |
| dwelling units | The number of homes in a building. |  | term |
| ECOA | Equal Credit Opportunity Act. Regulation B carries it out. |  | abbreviation |
| effective interest rate | The interest rate that includes the effect of the required stock and certain charges, as 12 CFR Part 617 defines it. |  | term |
| EIN | Employer Identification Number: a type of tax ID. |  | abbreviation |
| EIR | Effective interest rate. |  | abbreviation |
| Election | The screen label for class E, which the specification names Evidence: not mandated, but needed to show compliance with a legal requirement. |  | term |
| eligibility class | The kind of eligible borrower that rule AR-10 finds under 12 CFR Part 613, or "Ineligible". |  | term |
| escalation task | A task that the daily job opens for a legal deadline on the day that it is due. |  | term |
| escrow | An account in which the lender holds money of the borrower to pay insurance or taxes. |  | term |
| evaluated at | The time when the rule made the determination. |  | term |
| evaluator | The party that makes a valuation. |  | term |
| event | A thing that happened on an application, with its time. |  | term |
| Examiner | The role that audits. It reads only. |  | role |
| exception | An approved decision to give credit although a standard is not met. |  | term |
| existing exposure | The unpaid principal, undisbursed commitments and purchased interests of a party now, less the exclusions of 12 CFR 614.4358(b). |  | term |
| fact | One collected value, with its source and date. |  | term |
| FCA | Farm Credit Administration: the federal regulator of the Farm Credit System. |  | abbreviation |
| FCRA | Fair Credit Reporting Act. |  | abbreviation |
| FCS | Farm Credit System. |  | abbreviation |
| fee | A charge to the borrower. |  | term |
| fingerprint of the text | The SHA-256 code of the text of a notice. |  | term |
| FIPS code | A federal code for a place. A county code has 2 digits for one of the United States and 3 for the county. |  | technical name |
| FSO | Financial Services Officer: the name that many Farm Credit institutions use for the Loan Officer. |  | abbreviation |
| Funded | The status of an application after the first disbursement is released. |  | term |
| Funding Authorizer | The role that authorizes a disbursement. |  | role |
| Funding Releaser | The role that releases the money of an authorized disbursement. |  | role |
| gate | A check that stops an act until its conditions are met. | `block`, `blocks`, `stop` | term |
| general ledger account | The account of the accounting system in which the loan is booked. |  | term |
| GFE | Good faith estimate: the Regulation X estimate for a loan to which that requirement applies. |  | abbreviation |
| GIIN | Global Intermediary Identification Number: a tax number of a financial institution outside the United States. |  | abbreviation |
| HMDA | Home Mortgage Disclosure Act. Regulation C carries it out. |  | abbreviation |
| homeownership counseling list | The list of relevant housing counseling organizations for the applicant's location. A preview contains fictional organizations. |  | term |
| HPML | Higher-priced mortgage loan: a loan on a home whose annual percentage rate is above the APOR by a set margin. |  | abbreviation |
| HTML | HyperText Markup Language: the form of a web page. |  | technical name |
| HUD-1 | A settlement statement for a transaction to which the Regulation X requirement applies. |  | technical name |
| HVCRE | High volatility commercial real estate: a class of loan with a higher capital weight. |  | abbreviation |
| ID | Identifier: a value that names one record or one item of the specification. |  | abbreviation |
| In compliance | The compliance mark that shows that the regime applies and the product finds no problem in it. |  | term |
| income approach | A method of valuation that uses the income that the property can earn. |  | term |
| indeterminate | The code of the outcome "Not determined". |  | technical name |
| intent to proceed | The statement of the applicant that they want to continue after the Loan Estimate. |  | term |
| Internal | The class of a date that the institution sets for its own work (class O). |  | term |
| internal warning | A date that the institution sets to warn the staff (class O). | `internal deadline`, `internal deadlines`, `warning deadline`, `warning deadlines` | term |
| ITIN | Individual Taxpayer Identification Number: a type of tax ID. |  | abbreviation |
| JSON | JavaScript Object Notation: a text form for structured data. |  | technical name |
| LAR | Loan application register: the HMDA list of applications. |  | abbreviation |
| legal deadline | A date that a regulation sets (class M). | `due date`, `due dates` | term |
| legal description | The words that identify a property in the land records. |  | term |
| Legal requirement | The class of data, an act or a deadline that a regulation demands (class M). |  | term |
| LEI | Legal entity identifier: a code that names a legal entity. HMDA data uses it to name the lender. |  | abbreviation |
| lending limit | The largest amount that the institution may lend to one borrower and related borrowers. |  | term |
| lien position | The order in which a lender is paid from the collateral. |  | term |
| lineage | The chain from a determination to its facts, parameters and sources. |  | term |
| LLC | Limited liability company: a kind of legal entity. |  | abbreviation |
| loan | A credit request after booking. |  | term |
| Loan Estimate | The notice that gives the estimated terms and costs of the credit soon after the application. |  | technical name |
| Loan Officer | The role that owns the relationship with the borrower. Also named Financial Services Officer. |  | role |
| LOS | Loan origination system: the product that takes an application to a booked loan. |  | abbreviation |
| LTV | Loan-to-value: the loan amount as a percent of the value of the collateral. The product does not calculate it. |  | abbreviation |
| MAPR | Military annual percentage rate. It can include charges that are not in the Regulation Z APR. |  | abbreviation |
| Mark (parameter) | The column that shows how sure a parameter value is: checked in the regulation, choice of the project or not settled. |  | term |
| measured value | The value of an underwriting standard for this credit request. A person enters it. |  | term |
| met by | The column that shows what satisfied a legal deadline. |  | term |
| MLA | Military Lending Act. It protects certain military members and their dependents in covered consumer credit. |  | abbreviation |
| monitoring information | Facts about ethnicity, race and sex that the law makes the lender collect and hold apart from the credit decision. |  | term |
| mortgagee clause | The words in an insurance policy that name the lender who is paid for a loss. |  | term |
| NFIP | National Flood Insurance Program: the federal program of flood insurance for communities that take part. |  | abbreviation |
| Not determined | The outcome when the product cannot decide, for example because a fact is missing. |  | term |
| Not settled | A parameter mark: the value is not yet confirmed. |  | term |
| note rate | The interest rate in the promissory note. |  | term |
| notice | A document that the institution must give to a party. | `letter`, `letters`, `communication`, `communications` | term |
| notice of incompleteness | The notice that tells an applicant which items are missing. |  | term |
| notice recipient of the application | The party that gets the notices of the application. |  | term |
| older versions | The earlier determinations of the same rule for the same subject. |  | term |
| origination snapshot | A stored copy of the facts of a loan at the time of booking. |  | term |
| Out of compliance | The compliance mark that shows a missed legal deadline, or a condition of a gate that was not met and was passed. |  | term |
| outcome | The value of a determination, for example "covered". | `result`, `results` | term |
| override | An approved change of the outcome of a rule, stored apart from the determination. |  | term |
| PACE | Property Assessed Clean Energy: a kind of financing that is repaid with the property taxes. |  | abbreviation |
| parameter | A setting of the institution or of a regulation that a rule reads, with its dates. |  | term |
| party | A person or a legal entity with a role on an application. | `customer`, `customers`, `client`, `clients` | term |
| payee verification | The record of how the user made sure that the payee is correct. |  | term |
| permissible purpose | A reason that the Fair Credit Reporting Act accepts for reading a credit report. |  | term |
| principal applicant | The first applicant of an application, whose name the screens show. |  | term |
| private policy basis | The recorded reason why the institution accepts a private flood insurance policy, not an NFIP policy. |  | term |
| Qualified internal | A credential of an evaluator: a qualified person of the institution. |  | term |
| rate spread | The annual percentage rate minus the APOR. |  | term |
| Reg B | Regulation B. |  | abbreviation |
| Reg Z | Regulation Z. |  | abbreviation |
| regime | A group of rules of one regulation, for example "flood insurance". |  | term |
| Regime A | An outcome of rule AR-06, for consumer credit: written notice of action in 30 days. It is not the regime of a compliance mark. |  | technical name |
| Regime B | An outcome of AR-06: business or agricultural credit, gross revenue of 1,000,000 USD or less. Notice of action in 30 days. |  | technical name |
| Regime C | An outcome of AR-06: business or agricultural credit, revenue over 1,000,000 USD. Notice in a reasonable time. It is not Regulation C. |  | technical name |
| Regulation B | The rule on equal credit opportunity, 12 CFR Part 1002. |  | technical name |
| Regulation C | The rule on home mortgage disclosure, 12 CFR Part 1003. |  | technical name |
| Regulation Z | The rule on truth in lending, 12 CFR Part 1026. |  | technical name |
| relied-on valuation | The one valuation of a collateral that a person chose as the basis for the decision and for HMDA. |  | term |
| requirement | A numbered item of the specification. | `spec` | term |
| requirement number | The number of a requirement, for example "Requirement 151". It links to the item of the specification. |  | term |
| RESPA | Real Estate Settlement Procedures Act. The demonstration models specified origination duties under Regulation X. |  | abbreviation |
| respond by | The last date on which the applicant can supply the missing items. |  | term |
| retention class | The group of a record that sets how long the institution keeps it. |  | term |
| risk rating | The grade that shows the credit risk of a loan. |  | term |
| risk rating scale | The grades of the risk rating, from 1 (best) to 14 (worst). |  | term |
| risk weight | The percent of the loan amount that counts in the capital calculation. It can be more than 100. |  | term |
| rule | A test that the product applies to facts to make a determination. |  | term |
| rule version | The version of the rule that made a determination. |  | term |
| sales comparison approach | A method of valuation that compares the property with sales of similar properties. |  | term |
| scope of financing | The limits on what the institution can finance for an eligible borrower (rule AR-11, 12 CFR Part 613). |  | term |
| scorecard | The set of limits that gives a recommendation for a small loan. It does not decide. |  | term |
| scored decision | A decision that is equal to the recommendation of the scorecard. | `automatic decision`, `automatic decisions` | term |
| sent notice | One copy of a notice that went out, with its date and method. | `communication`, `communications` | term |
| SFHA | Special flood hazard area. |  | abbreviation |
| SFHDF | Standard Flood Hazard Determination Form: the form that records if a building is in a special flood hazard area. |  | abbreviation |
| SHA-256 | A method that makes a short code from a text, to show that the text did not change. |  | technical name |
| SOFR | Secured Overnight Financing Rate: a published interest rate that a variable rate can follow. |  | abbreviation |
| special flood hazard area | An area on a federal flood map with a high flood risk. Flood insurance duties apply to buildings there. |  | term |
| SSN | Social Security number: a type of tax ID. |  | abbreviation |
| status | The current position of an application, a task, a deadline or a disbursement. | `state`, `states` | term |
| target value | A value that a person wants the valuation to reach. An evaluator must not get it (12 CFR 614.4250(a)(7)). |  | term |
| task | A piece of work that the product gives to a user. |  | term |
| template version | The version of the text pattern of a notice. |  | term |
| threshold | The limit that a measured value is compared with. The institution sets it. |  | term |
| to verify | Words that show that the specification does not say, for example who the regulator or the receiver of a report is. |  | term |
| tolerance bucket | The group of a fee that sets how much the final charge can be more than the estimate: zero, 10 percent in total or no limit. |  | term |
| TRID | TILA-RESPA Integrated Disclosure: the rules for the Loan Estimate and the Closing Disclosure. |  | abbreviation |
| trigger event | The event that starts a deadline. |  | term |
| U.S.C. | United States Code: the collection of the federal laws. |  | abbreviation |
| ULI | Universal loan identifier: the HMDA number of one loan or application. |  | abbreviation |
| underwriting standard | A test of credit quality that the institution sets, with a threshold. |  | term |
| USD | United States dollar. |  | abbreviation |
| USPAP | Uniform Standards of Professional Appraisal Practice: the standards for the work of an appraiser. |  | abbreviation |
| valuation | A value of a collateral, of each kind. | `evaluation`, `evaluations` | term |
| value basis | The condition of the property that a value is for: "As is", "As completed" or "As stabilized". |  | term |
| YBS | Young, beginning and small farmers: a lending program that FCA monitors. |  | abbreviation |
