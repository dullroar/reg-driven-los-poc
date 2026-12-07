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
| access log | The record of each person who read or tried to read the monitoring information. |  | term |
| Administrator | The role that manages users, parameters, delegated authority and the demonstration clock. |  | role |
| adverse action | A refusal of credit, or a change of terms that the applicant did not ask for, as Regulation B defines it. |  | term |
| annual percentage rate | The yearly cost of the credit as a percent, which includes certain charges, as Regulation Z defines it. |  | term |
| API | Application programming interface: the way for a program to use the product without the screens. |  | abbreviation |
| APOR | Average prime offer rate: a published rate that the HPML test compares with the annual percentage rate. |  | abbreviation |
| application | The record of one request for credit, from the first contact to the final action. | `file`, `files`, `deal`, `deals`, `case`, `cases` | term |
| application number | The number of an application that a person can read, for example "A-2027-0012". |  | term |
| appraisal | A valuation by an appraiser who has a state licence or certificate. |  | term |
| Appraiser | The role that values a property. |  | role |
| Approver | The role that approves an act within its delegated authority. |  | role |
| APR | Annual percentage rate. |  | abbreviation |
| booking | The act that records a closed credit request as a loan. |  | term |
| CFR | Code of Federal Regulations: the collection of the rules of the United States agencies. |  | abbreviation |
| chartered territory | The states and counties in which the charter permits the institution to lend. |  | term |
| citation | The place in a regulation, for example "12 CFR 1026.19(e)". | `spec`, `reference`, `references` | term |
| Closer | The role that closes and books loans. |  | role |
| Closing Disclosure | The notice that gives the final terms and costs of the credit before the loan closes. |  | technical name |
| collateral | Property that secures a loan. |  | term |
| commitment | The written offer of the institution to lend on stated terms for a stated time. |  | term |
| compensating control | An approved extra check that is used when one person must do two duties that are usually apart. |  | term |
| compensating factors | Facts that support credit when a standard is not met. |  | term |
| compliance file | The page that shows the rules, facts, deadlines and notices of one application. |  | term |
| compliance mark | The shape, colour and text that show the compliance of one regime of one application. |  | term |
| Compliance Specialist | The role that monitors compliance for the lender. |  | role |
| condition before closing | A thing that must be true before the loan closes. | `stip`, `stips`, `stipulation`, `stipulations` | term |
| consummation | The time when the borrower becomes legally bound to the credit. |  | term |
| counteroffer | An offer of credit on terms that differ from the terms that the applicant asked for. |  | term |
| Credit Analyst | The role that analyses the credit and writes the credit narrative. | `underwriter`, `underwriters` | role |
| credit narrative | The text of the Credit Analyst that supports a decision. | `memo`, `memos`, `write-up`, `write-ups` | term |
| credit report | A report on the credit history of a person from a credit bureau. The bureau of the demonstration is fictional. |  | term |
| credit request | One loan that an application asks for. An application has one or more. | `request`, `requests` | term |
| credit review | The right of an applicant to ask a committee to look again at a refusal or a reduced loan. |  | term |
| credit score | A number that a model gives to show how probable it is that a person repays. |  | term |
| CSR | Customer Service Representative. |  | abbreviation |
| CSV | Comma-separated values: a simple form for a table in a text document. |  | technical name |
| Customer Service Representative | The role that enters the data, makes the documents and calls about missing items. |  | role |
| daily job | The task of the product that runs one time each day to update deadlines and statuses. |  | term |
| delegated authority | The power to approve credit that the institution gives to a role or a person, with limits. |  | term |
| demonstration clock | The date and time that the product uses in the demonstration. An Administrator can change it. |  | term |
| determination | The stored record of what one rule decided for one subject. | `result`, `results`, `finding`, `findings` | term |
| disbursement | A payment of loan money. |  | term |
| disclosure | A notice that gives the terms of the credit: Loan Estimate, Closing Disclosure, effective interest rate disclosure. |  | term |
| ECOA | Equal Credit Opportunity Act. Regulation B carries it out. |  | abbreviation |
| effective interest rate | The interest rate that includes the effect of the required stock and certain charges, as 12 CFR Part 617 defines it. |  | term |
| EIR | Effective interest rate. |  | abbreviation |
| escrow | An account in which the lender holds money of the borrower to pay insurance or taxes. |  | term |
| evaluator | The party that makes a valuation. |  | term |
| event | A thing that happened on an application, with its time. |  | term |
| Examiner | The role that audits. It reads only. |  | role |
| exception | An approved decision to give credit although a standard is not met. |  | term |
| fact | One collected value, with its source and date. |  | term |
| FCA | Farm Credit Administration: the federal regulator of the Farm Credit System. |  | abbreviation |
| FCRA | Fair Credit Reporting Act. |  | abbreviation |
| FCS | Farm Credit System. |  | abbreviation |
| fee | A charge to the borrower. |  | term |
| FSO | Financial Services Officer: the name that many Farm Credit institutions use for the Loan Officer. |  | abbreviation |
| Funding Authorizer | The role that authorizes a disbursement. |  | role |
| Funding Releaser | The role that releases the money of an authorized disbursement. |  | role |
| gate | A check that stops an act until its conditions are met. | `block`, `blocks`, `stop` | term |
| HMDA | Home Mortgage Disclosure Act. Regulation C carries it out. |  | abbreviation |
| HPML | Higher-priced mortgage loan: a loan on a home whose annual percentage rate is above the APOR by a set margin. |  | abbreviation |
| HVCRE | High volatility commercial real estate: a class of loan with a higher capital weight. |  | abbreviation |
| ID | Identifier: a value that names one record or one item of the specification. |  | abbreviation |
| intent to proceed | The statement of the applicant that they want to continue after the Loan Estimate. |  | term |
| internal warning | A date that the institution sets to warn the staff (class O). | `internal deadline`, `internal deadlines`, `warning deadline`, `warning deadlines` | term |
| JSON | JavaScript Object Notation: a text form for structured data. |  | technical name |
| LAR | Loan application register: the HMDA list of applications. |  | abbreviation |
| legal deadline | A date that a regulation sets (class M). | `due date`, `due dates` | term |
| lending limit | The largest amount that the institution may lend to one borrower and related borrowers. |  | term |
| lien position | The order in which a lender is paid from the collateral. |  | term |
| lineage | The chain from a determination to its facts, parameters and sources. |  | term |
| loan | A credit request after booking. |  | term |
| Loan Estimate | The notice that gives the estimated terms and costs of the credit soon after the application. |  | technical name |
| Loan Officer | The role that owns the relationship with the borrower. Also named Financial Services Officer. |  | role |
| LOS | Loan origination system: the product that takes an application to a booked loan. |  | abbreviation |
| monitoring information | Facts about ethnicity, race and sex that the law makes the lender collect and hold apart from the credit decision. |  | term |
| note rate | The interest rate in the promissory note. |  | term |
| notice | A document that the institution must give to a party. | `letter`, `letters`, `communication`, `communications` | term |
| notice of incompleteness | The notice that tells an applicant which items are missing. |  | term |
| origination snapshot | A stored copy of the facts of a loan at the time of booking. |  | term |
| outcome | The value of a determination, for example "covered". | `result`, `results` | term |
| override | An approved change of the outcome of a rule, stored apart from the determination. |  | term |
| parameter | A setting of the institution or of a regulation that a rule reads, with its dates. |  | term |
| party | A person or a legal entity with a role on an application. | `customer`, `customers`, `client`, `clients` | term |
| permissible purpose | A reason that the Fair Credit Reporting Act accepts for reading a credit report. |  | term |
| principal applicant | The first applicant of an application, whose name the screens show. |  | term |
| regime | A group of rules of one regulation, for example "flood insurance". |  | term |
| requirement | A numbered item of the specification. | `spec` | term |
| retention class | The group of a record that sets how long the institution keeps it. |  | term |
| risk rating | The grade that shows the credit risk of a loan. |  | term |
| rule | A test that the product applies to facts to make a determination. |  | term |
| scorecard | The set of limits that gives a recommendation for a small loan. It does not decide. |  | term |
| scored decision | A decision that is equal to the recommendation of the scorecard. | `automatic decision`, `automatic decisions` | term |
| sent notice | One copy of a notice that went out, with its date and method. | `communication`, `communications` | term |
| SHA-256 | A method that makes a short code from a text, to show that the text did not change. |  | technical name |
| special flood hazard area | An area on a federal flood map with a high flood risk. Flood insurance duties apply to buildings there. |  | term |
| status | The current position of an application, a task, a deadline or a disbursement. | `state`, `states` | term |
| task | A piece of work that the product gives to a user. |  | term |
| TRID | TILA-RESPA Integrated Disclosure: the rules for the Loan Estimate and the Closing Disclosure. |  | abbreviation |
| ULI | Universal loan identifier: the HMDA number of one loan or application. |  | abbreviation |
| USD | United States dollar. |  | abbreviation |
| valuation | A value of a collateral, of each kind. | `evaluation`, `evaluations` | term |
| YBS | Young, beginning and small farmers: a lending program that FCA monitors. |  | abbreviation |
