# FCA duties after denial or withdrawal: flood, escrow, territory, lending limit, borrower rights, appraisal, YBS

This note gives the rule text that a coding agent needs to set the status of a deadline row after an application is denied or withdrawn. The lender is a fictional Agricultural Credit Association (ACA) in Iowa. The Farm Credit Administration (FCA) regulates it. For each duty, the note quotes the words that trigger the duty and the words that set its time. It then gives a reading of what happens when no loan is made. The note also covers flood coverage for several buildings, borrower rights, appraisals, and the young, beginning and small farmer (YBS) classification. This note is not legal advice.

Date read: 2026-12-09

## How to read this note

- Text in quotation marks is the exact text of the source, with straight quotation marks.
- "Inference of the author" marks a reading that the source does not state.
- "NOT VERIFIED" marks an item that the author did not read in an official source.
- SFHA: special flood hazard area. NFIP: National Flood Insurance Program. HPML: higher-priced mortgage loan. CRC: credit review committee.
- "Q&A" is the interagency Questions and Answers Regarding Flood Insurance, 87 FR 32826 (May 31, 2022). It is agency guidance, not regulation text.

## Sources

| Item | URL |
| --- | --- |
| 12 CFR parts 614 and 617 | `https://www.ecfr.gov/api/versioner/v1/full/2026-12-04/title-12.xml?part=614` and `?part=617` |
| 12 CFR 613.3000, 613.3005, 613.3030 | same interface, `?part=613&section=613.3030` |
| 12 CFR 1026.2, 1026.3, 1026.35 | same interface, `?part=1026&section=1026.35` |
| Comments to 1026.35(b) | same interface, `?part=1026&appendix=Supplement I to Part 1026` |
| Flood Q&A, FR Doc 2022-10414 | `https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm` |
| The same Q&A as the FCA publishes it | `https://www.fca.gov/bank-oversight/guidance-faqs/flood-insurance` |
| FCA Bookletter BL-040, revised December 29, 2023 | `https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf` |

- The eCFR reported title 12 as up to date as of 2026-12-07. The last amendment date was 2026-12-04. The reader page of a section is `https://www.ecfr.gov/current/title-12/section-614.4930`. The author read the XML, not the reader pages.
- All official hosts answered. The author did not use law.cornell.edu or consumerfinance.gov.
- The FCA page says that the Federal Register document "constitutes the official version of the Q&As". Q&A Amount 6 has the same text on the two hosts.

## A. Duties that depend on a loan

Status words: open, met, missed, not_applicable. Denial and withdrawal give the same result for all seven duties, because no trigger in the table is a credit decision. The last two columns are inferences of the author.

| Duty | Cite | Trigger words | Timing words | After denial or withdrawal | After a reversed denial |
| --- | --- | --- | --- | --- | --- |
| 1. Escrow account for an HPML | 12 CFR 1026.35(b)(1) | "a creditor may not extend a higher-priced mortgage loan secured by a first lien on a consumer's principal dwelling unless an escrow account is established before consummation for payment of property taxes and premiums for mortgage-related insurance required by the creditor" | "before consummation". 1026.2(a)(13): "Consummation means the time that a consumer becomes contractually obligated on a credit transaction." | not_applicable, never missed. The rule is a condition on the act "extend". No loan is extended. | open. Due before consummation. |
| 2. Standard flood hazard determination form | 12 CFR 614.4940(a), (b) | "A System institution shall use the standard flood hazard determination form developed by the Administrator of FEMA when determining whether the building or mobile home offered as collateral security for a loan is or will be located in a special flood hazard area in which flood insurance is available under the 1968 Act." | None in the section. Q&A Other Security Interests 2: a designated loan "requires a flood determination before the loan is made". Retention: "for the period of time the System institution owns the loan." | Determination made on the form before the decision: met. No determination: not_applicable. The Q&A puts the determination before the loan is made. No loan will be made. | A determination exists for this application and building: met. If not: open, due before the loan is made. |
| 3. Notice of special flood hazards | 12 CFR 614.4955(a), (c), (d) | "When a System institution makes, increases, extends, or renews a loan secured by a building or a mobile home located or to be located in a special flood hazard area, the System institution shall mail or deliver a written notice to the borrower and to the servicer in all cases whether or not flood insurance is available under the 1968 Act for the collateral securing the loan." | Borrower: "within a reasonable time before the completion of the transaction". Servicer: "as promptly as practicable after the System institution provides notice to the borrower". Q&A Notice 2: "The Agencies generally regard 10 calendar days as a 'reasonable' time interval." | Not delivered: not_applicable. Delivered before the decision: met. The time counts back from "the completion of the transaction". No transaction completes. | open, unless a delivered notice with a record of receipt exists for the same transaction. |
| 4. Flood insurance purchase | 12 CFR 614.4930(a) | "A System institution shall not make, increase, extend, or renew any designated loan unless the building or mobile home and any personal property securing the loan is covered by flood insurance for the term of the loan." | No date words. Q&A Applicability 15: "A lender should use the loan 'closing date' to determine the date by which flood insurance must be in place for a designated loan." | not_applicable. The rule prohibits the act "make" without coverage. No loan is made. | open. Coverage is due on the closing date. |
| 5. Escrow of flood insurance premiums | 12 CFR 614.4935(a)(1) | "shall require the escrow of all premiums and fees for any flood insurance required under § 614.4930 for any designated loan secured by residential improved real estate or a mobile home that is made, increased, extended, or renewed on or after January 1, 2016" | "payable with the same frequency as payments on the designated loan are required to be made for the duration of the loan" | not_applicable. The duty applies to a loan "that is made". It depends on duty 4, which is gone. | open, unless an exception in (a)(2) or (c) applies. |
| 6. Loan outside the chartered territory | 12 CFR 614.4070(b), (c) | (b): "provided notice is given to all Farm Credit institutions providing similar credit in the territory(ies) in which the operations being financed are conducted". (b): "only if the concurrence of Farm Credit institutions providing similar credit for the territories in which the operations are conducted is obtained". (c)(1): "If a loan is made to an eligible borrower whose operations are conducted wholly outside the chartered territory of the lending bank or association, the lending institution shall obtain concurrence of all Farm Credit institutions providing similar credit in the territory(ies) in which the operation being financed is conducted." | No date words. The word "before" is not in the section. Notice and concurrence are conditions on "may finance" and "may lend". | Not done: not_applicable. Done before the decision: met. Each condition attaches to financing or lending. | open, due before the loan is made. |
| 7. Lending limit | 12 CFR 614.4353, 614.4350, 614.4360 | "No direct lender association may make a loan to a borrower if the consolidated amount of all loans outstanding and undisbursed commitments to that borrower exceed 15 percent of the association's lending and leasing limit base." | 614.4360(a): "on the date the loan is made, and at all times thereafter". 614.4350(c): "An institution 'makes a loan or lease' when it enters into a commitment to lend or lease, advances new funds, substitutes a different borrower or lessee for a borrower or lessee who is released, or where any other person's liability is added to the outstanding loan, lease or commitment." | No commitment made: not_applicable. A legally binding commitment made before the withdrawal: the test applied on the commitment date, and its result (met or missed) stays. | open. Test on the date of the commitment or advance. |

### A.1 HPML escrow

Definition, 1026.35(a)(1): an HPML is "a closed-end consumer credit transaction secured by the consumer's principal dwelling with an annual percentage rate that exceeds the average prime offer rate for a comparable transaction as of the date the interest rate is set" by "1.5 or more percentage points" (first lien within the Freddie Mac purchase limit), "2.5 or more percentage points" (first lien above that limit) or "3.5 or more percentage points" (subordinate lien). The escrow duty applies only to a first lien. Regulation Z does not apply to "An extension of credit primarily for a business, commercial or agricultural purpose" (1026.3(a)(1)).

Exemptions, 1026.35(b)(2):

- (i) "An escrow account need not be established for": "A transaction secured by shares in a cooperative"; "A transaction to finance the initial construction of a dwelling"; "A temporary or 'bridge' loan with a loan term of twelve months or less"; "A reverse mortgage transaction subject to § 1026.33"; "A PACE transaction".
- (ii) Insurance premiums only, not taxes: loans on dwellings in "condominiums, planned unit developments, or other common interest communities" where the governing association must "maintain a master policy insuring all dwellings."
- (iii) A small creditor, "if, at the time of consummation" four conditions are true. (A) In the preceding calendar year it extended a first-lien covered transaction in a "rural" or "underserved" area. (B) It and its affiliates extended "no more than 2,000" first-lien covered transactions that were sold. (C) It and its affiliates "had total assets of less than $2,000,000,000", adjusted each year. (D) "Neither the creditor nor its affiliate maintains an escrow account" for consumer credit that it services, with two exceptions. The comment says: "For calendar year 2026, the asset threshold is $2,785,000,000."
- (vi) An exemption for "a creditor that is an insured depository institution or insured credit union". Inference of the author: an ACA is neither. NOT VERIFIED.

Two duties in 1026.35(c) do not depend on consummation. They stay live after denial or withdrawal:

- (c)(5)(ii): the appraisal disclosure is due "no later than the third business day after the creditor receives the consumer's application for a higher-priced mortgage loan".
- (c)(6)(ii)(B): the copy of each appraisal is due "In the case of a loan that is not consummated, no later than 30 days after the creditor determines that the loan will not be consummated."

### A.2 Determination form: scope

614.4920(b): "Sections 614.4940 and 614.4950 apply to loans secured by buildings or mobile homes, regardless of location." The form duty does not apply to a loan that only bare land secures.

### A.4 Purchase requirement: amount and exemptions

Amount, 614.4930(a): "The amount of insurance must be at least equal to the lesser of the outstanding principal balance of the designated loan or the maximum limit of coverage available for the particular type of property under the 1968 Act. Flood insurance coverage under the 1968 Act is limited to the building or mobile home and any personal property that secures a loan and not the land itself."

Designated loan, 614.4925: "a loan secured by a building or mobile home that is located or to be located in a special flood hazard area in which flood insurance is available under the 1968 Act."

The exemptions are in 614.4932, not in 614.4930(c). Paragraph 614.4930(c) is about private flood insurance. "The flood insurance requirement prescribed by § 614.4930 does not apply with respect to":

- (a) "Any State-owned property covered under a policy of self-insurance satisfactory to the Administrator of FEMA".
- (b) "Property securing any loan with an original principal balance of $5,000 or less and a repayment term of one year or less".
- (c) "Any structure that is a part of any residential property but is detached from the primary residential structure of such property and does not serve as a residence."

Terms of (c):

- "'A structure that is a part of a residential property' is a structure used primarily for personal, family, or household purposes, and not used primarily for agricultural, commercial, industrial, or other business purposes".
- "A structure is 'detached' from the primary residential structure if it is not joined by any structural connection to that structure".
- "'Serve as a residence' shall be based upon the good faith determination of the System institution that the structure is intended for use or actually used as a residence, which generally includes sleeping, bathroom, or kitchen facilities."

A barn or shed that the borrower uses primarily for farming does not get exemption (c).

### A.5 Flood escrow: exceptions, small lender, notice, option

Exceptions, 614.4935(a)(2). "Paragraph (a)(1) of this section does not apply if":

- (i) "The loan is an extension of credit primarily for business, commercial, or agricultural purposes".
- (ii) "The loan is in a subordinate position to a senior lien secured by the same residential improved real estate or mobile home for which the borrower has obtained flood insurance coverage that meets the requirements of § 614.4930".
- (iii) "Flood insurance coverage for the residential improved real estate or mobile home is provided by a policy that: (A) Meets the requirements of § 614.4930; (B) Is provided by a condominium association, cooperative, homeowners association, or other applicable group; and (C) The premium for which is paid by the condominium association, cooperative, homeowners association, or other applicable group as a common expense".
- (iv) "The loan is a home equity line of credit".
- (v) "The loan is a nonperforming loan, which is a loan that is 90 or more days past due and remains nonperforming until it is permanently modified or until the entire amount past due, including principal, accrued interest, and penalty interest incurred as the result of past due status, is collected or otherwise discharged in full".
- (vi) "The loan has a term of no longer than 12 months."

Paragraph (a)(2) has these six exceptions and no others. Under (a)(3), if an exception ends during the term, the lender must require the escrow "as soon as reasonably practicable".

Small lender exception, 614.4935(c)(1): "Except as may be required under applicable State law, paragraphs (a), (b), and (d) of this section do not apply to a System institution: (i) That has total assets of less than $1 billion as of December 31 of either of the two prior calendar years; and (ii) On or before July 6, 2012: (A) Was not required under Federal or State law to deposit taxes, insurance premiums, fees, or any other charges in an escrow account for the entire term of any loan secured by residential improved real estate or a mobile home; and (B) Did not have a policy of consistently and uniformly requiring the deposit of taxes, insurance premiums, fees, or any other charges in an escrow account for any loans secured by residential improved real estate or a mobile home."

Both (i) and (ii) are necessary. The rule does not adjust the $1 billion for inflation. Under (c)(2), the exception ends when the institution "had assets of $1 billion or more for two consecutive calendar year ends". It must then escrow "for any designated loan made, increased, extended, or renewed on or after July 1 of the first calendar year of changed status."

Notice, 614.4935(b): the lender "shall mail or deliver a written notice with the notice provided under § 614.4955 informing the borrower that the System institution is required to escrow all premiums and fees for required flood insurance". The escrow notice has the same time as the notice of duty 3.

Option to escrow, 614.4935(d): this paragraph is about loans that were outstanding on a fixed date. It is not relevant to an application.

Residential improved real estate, 614.4925: "real estate upon which a home or other residential building is located or to be located."

### A.6 Territory: the cases of 614.4070

- (a) No notice and no concurrence: the association "may finance eligible borrower operations conducted wholly within its chartered territory regardless of the residence of the applicant."
- (b) Notice: the borrower is "headquartered and operating in its territory", and the operation is "conducted partially outside its territory". Concurrence: the borrower is "headquartered outside its territory".
- (c) Concurrence, for operations "conducted wholly outside its chartered territory". The loans must also be "authorized by the policies of the bank and/or association involved" and "appropriately designated".

The section speaks of the place of the "operations", not of a home. How it applies to a rural home loan with no farm operation: NOT VERIFIED.

### A.7 Lending limit: definitions

- Base timing, 614.4351(b): "The lending limit base will be calculated on a monthly basis as of the preceding month end."
- Commitment, 614.4350(b): "a legally binding obligation to extend credit, enter into lease financing, purchase or participate in loans or leases, or pay the obligation of another, which becomes effective at the time such commitment is made."
- Loan, 614.4350(c): "any extension of, or commitment to extend, credit authorized under the Act".
- Computation, 614.4358(a)(1): "The total unpaid principal of all loans and lease balances outstanding and the total amount of undisbursed commitments".

A commitment counts as a loan from the date of the commitment. An application is not a commitment. The regulation does not say whether an approval letter is a "legally binding obligation".

## B. Flood insurance for several buildings (Q&A)

### Amount 5

Question: "How much insurance is required on a building located in an SFHA in a participating community?"

Answer: the lesser of "The outstanding principal balance of the loan(s)" and "The maximum amount of insurance available under the NFIP". The second amount is the lesser of "The maximum limit available for the type of structure" and "The 'insurable value' of the structure."

Numbers: one equipment shed in an SFHA. Principal balance $300,000. NFIP limit $500,000. Insurable value $30,000. "The minimum amount of insurance required by the Regulation for the equipment shed is $30,000."

### Amount 6

Question: "Is flood insurance required for each building when the real estate security contains more than one building located in an SFHA in a participating community? If so, how much coverage is required?"

Answer: "Yes. The lender must determine the amount of insurance required on each building and add these individual amounts together. The total amount of required flood insurance is the lesser of: The outstanding principal balance of the loan(s); or The maximum amount of insurance available under the NFIP, which is the lesser of: The maximum limit available for the type of structures; or The 'insurable value' of the structures." Also: "The amount of total required flood insurance can be allocated among the secured buildings in varying amounts, but all buildings in an SFHA must be covered in accordance with the statutory requirement."

Numbers: "Lender makes a loan in the principal amount of $150,000 secured by five non-residential buildings, only three of which are located in SFHAs within participating communities."

- Outstanding loan principal: $150,000.
- NFIP limit: $500,000 for each building, "or $1.5 million total".
- Insurable value: "$100,000 for each non-residential building for which insurance is required, or $300,000 total".
- Result: "Amount of insurance required for the three buildings is $150,000. This amount of required flood insurance could be allocated among the three buildings in varying amounts, so long as each is covered in accordance with the statutory requirement."

Inference of the author, as a formula:

`total_required = min(loan principal, sum over each SFHA building of min(NFIP limit, insurable value))`

The principal balance caps the total once for the loan. It does not cap each building or each collateral record. Here: min(150,000, 100,000 + 100,000 + 100,000) = 150,000. A method that caps each of three collateral records at the loan amount gives 300,000, which is wrong.

Allocation: the Q&A gives no minimum for one building. Q&A Other Security Interests 7 says that coverage is sufficient "so long as some reasonable amount of insurance is allocated to each category." Inference of the author: each SFHA building must have coverage above zero, and the sum must be at least the total.

### Amount 7

Question: "If the insurable value of a building or mobile home securing a designated loan is less than the outstanding principal balance of the loan, must a lender require the borrower to obtain flood insurance up to the balance of the loan?"

Answer: "No." Lenders use "the insurable value of the building". The answer gives no numbers.

### Other answers that the tests need

- Amount 1, NFIP limits: $250,000 for a single-family or two-to-four family dwelling. $500,000 for other buildings, which "includes all non-residential buildings". The Q&A uses the NFIP manual of April 2021. Later limits: NOT VERIFIED.
- Applicability 3: "Buildings 1 and 2 are located in an SFHA and the community participates in the NFIP; Building 3 is not located in an SFHA; and Buildings 4 and 5 are located in an SFHA, but the communities do not participate in the NFIP." Result: "the lender is required to obtain insurance only on buildings 1 and 2."
- Other Security Interests 7: a $200,000 loan, a warehouse with an insurable value of $150,000, inventory worth $100,000. The requirement "could be satisfied by placing $150,000 worth of flood insurance coverage on the warehouse" and "$50,000 worth of contents flood insurance coverage on the inventory".
- SFHDF 4: the same lender can rely on an earlier determination "only if the original determination was made not more than seven years before the date of the transaction, the basis for the determination was set forth on the SFHDF, and there were no map revisions or updates affecting the security property since the original determination was made."

### Escrow category

- Escrow 4: "Until the loan experiences a triggering event, the lender is not required to escrow flood insurance premiums and fees", with two exceptions.
- Escrow Small Lender Exception 1: the $1 billion test uses "the assets held at the lending institution level".
- Escrow Loan Exceptions 1: "Extensions of credit primarily for business, commercial or agricultural purposes are not subject to the escrow requirement for flood insurance premiums and fees, even if such loans are secured by residential improved real estate or a mobile home."
- Escrow Loan Exceptions 4: a construction-permanent loan "would not qualify for the 12 month-exception from escrow, even if one phase of the loan is for 12 months or less."

One loan, several properties or buildings: no Escrow question answers this case. Inference of the author from the rule text: the exceptions of 614.4935(a)(2) test the loan, not each building. If no exception applies, the escrow covers "all premiums and fees for any flood insurance required under § 614.4930". Insurance on a building that 614.4932 exempts is not "required", so its premium is outside the duty.

## C. Borrower rights, 12 CFR part 617

Subpart A of part 617 is "General" (617.7000 to 617.7015). Effective interest rates are subpart B (617.7100 to 617.7135). Differential rates are subpart C (617.7200). Actions on applications are subpart D (617.7300 to 617.7315).

### Definitions, 617.7000

- Qualified lender: "A System institution, except a bank for cooperatives, that makes loans as defined in this section". An ACA is one.
- Loan: "an extension of credit made to a farmer, rancher, or producer or harvester of aquatic products, for any agricultural or aquatic purpose and other credit needs of the borrower".
- Loan application: "a complete oral or written request for an extension of credit made in accordance with a qualified lender's procedures for the type of credit requested. An application is complete when the qualified lender receives all the information normally obtained and used in evaluating applications for credit."
- Adverse credit decision: "a credit decision where a qualified lender: (1) Decides not to make a loan to an applicant; (2) Approves a loan in an amount less than the applicant requested; or (3) Denies an application for restructuring."

Inference of the author: a rural home loan to a person who is not a farmer (613.3030) does not match the words of "loan". Part 617 then gives that applicant no rights. NOT VERIFIED against the Farm Credit Act or FCA guidance.

### Effective interest rate (subpart B) and differential rates (subpart C)

- Who, 617.7100(a): "A qualified lender must make the disclosures required by subparts B and C of this part to borrowers for all loans not subject to the Truth in Lending Act."
- When, 617.7105(a): "A qualified lender must provide written effective interest rate disclosure for each loan no later than the time of loan closing."
- Allocation policy, 617.7125(c): "A qualified lender must also establish policies and procedures for determining major assumptions used in calculating the effective interest rate, e.g., criteria on how the cost of borrower stock (or participation certificates) and loan origination charges are assigned or allocated among multiple loans obtained by a borrower simultaneously." The regulation gives no formula. The policy of the lender gives it.
- Differential rates, 617.7200: "A qualified lender that offers more than one rate of interest to borrowers must notify each borrower of the right to request a review of the interest rate charged on his or her loan no later than the time of loan closing."

These disclosures depend on a loan that closes. After denial or withdrawal there is no closing. Inference of the author: not_applicable. The policy duty of 617.7125(c) is a duty of the institution, not of one application.

### Notice of action and review (subpart D)

617.7300: "Each qualified lender must make its decision on a loan application as quickly as possible. The qualified lender must provide prompt written notice of its decision to the applicant. The qualified lender is required to notify all primary applicants." Also: "If the qualified lender makes an adverse credit decision on a loan application, the notice must include: (a) The specific reasons for the qualified lender's decision; (b) A statement that the applicant may request a review of the decision; (c) A statement that a written request for review must be made within 30 days after the applicant receives the qualified lender's notice; and (d) A brief explanation of the process for seeking review of the decision, including the independent collateral evaluation review process, whom to contact for access to information, and the applicant's right to appear in person before the credit review committee (CRC)."

- The decision and the "prompt written notice" depend on a loan application alone. Approval and denial both need the notice. The text gives no number of days.
- Items (a) to (d) depend on an adverse credit decision. An approval for less than the requested amount is one.
- A denial starts these duties. It does not end them.
- Inference of the author: a withdrawal before a decision leaves no "decision" to notify, so the row is not_applicable. Regulation B (12 CFR part 1002) has its own notice rules. The author did not read it.

CRC, 617.7305: "The CRC may only review adverse credit decisions at the request of the applicant or borrower. The CRC has the ultimate decision-making authority on the loan or application under review."

Process, 617.7310:

- (a) "The qualified lender must inform the applicant or borrower 15 days in advance of the CRC meeting".
- (d) "an applicant may request an independent collateral evaluation of the agricultural real estate securing the loan or being offered as security, regardless of whether collateral was an identified reason for the adverse credit decision."
- (d)(1) "The CRC must provide the applicant or borrower with a list of three independent evaluators approved by the qualified lender within 30 days of the request for an independent collateral evaluation."
- (d)(2) "The applicant or borrower must enter into a contractual arrangement for evaluation services within 30 days of receiving the names of three approved independent evaluators." "The applicant or borrower is responsible for the costs of the independent evaluation."
- (e) "The CRC must reach a decision, and it must be the final decision of the qualified lender, not later than 30 days after the meeting on the request under review."

Reversed denial: a CRC decision for the applicant is "the final decision of the qualified lender". The application goes on to a loan. The duties of section A become open again (inference of the author).

## D. Appraisals, 12 CFR 614.4260 and 614.4265

Requirement, 614.4260(b):

- "(1) Appraisals for real estate-related financial transactions with transaction values of more than $250,000 shall be performed by a qualified appraiser who is a State licensed or a State certified real estate appraiser."
- "(2) Appraisals for real estate-related financial transactions with transaction values of more than $1,000,000 shall be performed by a qualified appraiser who is a State certified real estate appraiser."

Transaction value, 614.4240(u)(1): "the amount of the loan, loan commitment, or other extensions of credit".

Exemptions, 614.4260(c): such an appraisal "is not required for any real estate-related financial transaction in which any of the following conditions are met":

- (1) "The transaction value is $250,000 or less".
- (2) "The transaction is a 'business loan' as defined in § 614.4240(e) that: (i) Has a transaction value of $1,000,000 or less; and (ii) Is not dependent on income derived from the sale or cash rental of real estate as the primary source of repayment".
- (3) to (7): five other exemptions that do not depend on the loan purpose.

Documentation, 614.4260(c): "the institution must have documentation justifying the use of such exceptions in the applicable loan file(s). In addition, the institution must document that the repayment of a 'business loan' is not dependent on income derived from the sale or cash rental of real estate."

Business loan, 614.4240(e): a loan "to any corporation, general or limited partnership, business trust, joint venture, sole proprietorship, or other business entity (including entities and individuals engaged in farming enterprises)."

Is the "primary source of repayment" test only for business loans? In 614.4260, yes. The words are only in (c)(2)(ii) and in the documentation sentence. Both name a "business loan". A consumer-purpose home loan is not a business loan. Exemption (2) is not available to it, and the test is not relevant to it. The $250,000 threshold of (c)(1) decides. Below the thresholds, 614.4260(a) still requires a valuation.

Income-producing property, 614.4265(c): "At a minimum, the institution shall develop and document the evaluation of the income and debt servicing capacity for the property and operation where the transaction value exceeds $250,000 and the real estate taken as collateral: (1) Is an integral part of and supports the principal source of loan repayment; or (2) Is not an integral part of and does not support the principal source of loan repayment, but has demonstrable rental market appeal, is statutorily required, and fully or partially constitutes an integral part of an agricultural or aquatic operation."

Paragraph 614.4265(c) says "principal source of loan repayment". It does not name business loans. It applies by transaction value and by the role of the real estate.

## E. Young, beginning and small farmers (YBS)

Regulation, 614.4165(a)(1): "the term 'credit' includes: (i) Loans made to farmers, ranchers, and producers or harvesters of aquatic products under title I or II of the Act".

BL-040, "YBS definitions":

- "Young: A farmer, rancher, or producer or harvester of aquatic products who is 35 years old or younger as of the date the loan is originally made."
- "Beginning: A farmer, rancher, or producer or harvester of aquatic products who has 10 years or less of farming, ranching, or aquatic experience as of the date the loan is originally made."
- "Small: A farmer, rancher, or producer or harvester of aquatic products who normally generates less than $350,000 in annual gross cash farm income of agricultural or aquatic products."

Rural home loan, 613.3030(a)(1): "Rural homeowner means an individual who resides in a rural area and is not a bona fide farmer, rancher, or producer or harvester of aquatic products."

Answer: each YBS definition starts with "A farmer, rancher, or producer or harvester of aquatic products". A rural homeowner under 613.3030 is by definition not one. Inference of the author: a rural home loan to a non-farmer is outside the YBS classification. The age of the borrower does not change this.

The borrower decides, not the purpose. BL-040: "Sound and constructive credit may include credit for both nonagricultural and agricultural purposes." A home loan to a farmer under 613.3000(b) ("for any agricultural or aquatic purpose and for other credit needs") can be a YBS loan.

BL-040 refers to "our annual YBS call report instructions" for more guidance. The author did not read them. NOT VERIFIED.

## Test cases that follow from the text

Each expected status after denial or withdrawal is an inference of the author.

1. HPML escrow. Input: first-lien HPML on a principal dwelling, no escrow account, application denied. Expected: not_applicable, not missed. Cite: 12 CFR 1026.35(b)(1).
2. Flood notice. Input: building in an SFHA, notice not delivered, application withdrawn. Expected: not_applicable. With a delivered notice and a receipt on file: met. Cite: 12 CFR 614.4955(a), (c), (d).
3. Determination form. Input: form completed before the denial. Expected: met. Input: no determination. Expected: not_applicable. Cite: 12 CFR 614.4940(a).
4. Purchase and flood escrow. Input: designated loan, no policy, no escrow, application denied. Expected: both rows not_applicable. Cite: 12 CFR 614.4930(a), 614.4935(a)(1).
5. Reversed denial. Input: the CRC reverses a denial of a farm loan on a building in an SFHA. Expected: purchase, notice and escrow rows are open again. Each due date counts from the new closing date. Cite: 12 CFR 617.7305, 617.7310(e), 614.4930(a), 614.4955(c).
6. Several buildings. Input: principal $150,000. Five non-residential buildings, three in an SFHA in a participating community. Insurable value $100,000 each. NFIP limit $500,000 each. Expected: total required coverage $150,000 for the loan, not $300,000. Coverage of $50,000 on each of the three passes. Coverage of $100,000, $25,000 and $25,000 passes. Coverage of $150,000 on one building and $0 on the others fails. Three collateral records give the same result. Cite: Q&A Amount 6; 12 CFR 614.4930(a).
7. One building. Input: principal $300,000, one equipment shed in an SFHA, insurable value $30,000. Expected: required coverage $30,000. Cite: Q&A Amount 5.
8. Building and contents. Input: principal $200,000, warehouse with insurable value $150,000, inventory worth $100,000. Expected: $150,000 on the building and $50,000 on the contents passes. Cite: Q&A Other Security Interests 7.
9. Location. Input: buildings 1 and 2 in an SFHA in a participating community, building 3 not in an SFHA, buildings 4 and 5 in an SFHA in communities that do not participate. Expected: insurance required on buildings 1 and 2 only. Cite: Q&A Applicability 3.
10. Flood escrow. Input A: agricultural-purpose loan, farmhouse in an SFHA. Expected: no escrow duty. Input B: consumer-purpose first-lien loan, 30-year term, home in an SFHA, lender assets of $1 billion or more at both prior year ends. Expected: escrow required. Input C: as B, term of 12 months. Expected: no escrow duty. Input D: as B, construction-permanent loan with a 12-month construction phase. Expected: escrow required. Input E: as B, lender assets below $1 billion at one of the two prior year ends, both July 6, 2012 conditions met. Expected: no escrow duty. Cite: 12 CFR 614.4935(a)(2)(i), (a)(2)(vi), (c)(1); Q&A Escrow Loan Exceptions 4.
11. Detached structure. Input: consumer home loan, house and detached garage in an SFHA, garage with no sleeping, bathroom or kitchen facilities. Expected: insurance required on the house, not on the garage. Input: farm loan, machine shed used for farming. Expected: insurance required on the shed. Cite: 12 CFR 614.4932(c).
12. Territory. Input A: operations wholly in the territory, applicant lives outside. Expected: no notice, no concurrence. Input B: borrower headquartered and operating in the territory, operations partly outside. Expected: notice. Input C: borrower headquartered outside, operations partly inside. Expected: concurrence. Input D: case C, denied before concurrence. Expected: not_applicable. Cite: 12 CFR 614.4070.
13. Lending limit (numbers of the author). Input: base $40,000,000 at the preceding month end, so the limit is $6,000,000. Loans outstanding plus undisbursed commitments: $5,500,000. New commitment: $600,000. Expected: $6,100,000 exceeds the limit, and the association may not make the commitment. A new commitment of $500,000 gives $6,000,000, which does not exceed the limit. An application with no commitment, then withdrawn: not_applicable. Cite: 12 CFR 614.4353, 614.4350(c), 614.4351(b), 614.4360(a).
14. Notice of action. Input A: farm loan application, denied. Expected: prompt written notice with the reasons, the right to a review, the 30-day limit and the process. The rows stay live after the denial. Input B: approved for less than the requested amount. Expected: the same four items. Input C: CRC meeting on day 0. Expected: the applicant was informed 15 days in advance, and the decision is due by day 30. Input D: withdrawn before a decision. Expected: no decision notice under part 617. Cite: 12 CFR 617.7000, 617.7300, 617.7310(a), (e).
15. Appraisal and YBS. Input A: business loan to a farmer, $800,000, repayment from crop sales. Expected: no licensed or certified appraiser required, with the reason on file. Input B: as A, repayment primarily from cash rent of real estate. Expected: State licensed or State certified appraiser. Input C: business loan of $1,200,000. Expected: State certified appraiser. Input D: consumer rural home loan of $300,000 to a non-farmer. Expected: State licensed or State certified appraiser. Input E: the same loan, borrower 30 years old. Expected: not a YBS loan. Cite: 12 CFR 614.4260(b), (c), 614.4240(e), 613.3030(a)(1), 614.4165(a); BL-040.

## Items that are NOT VERIFIED

- Whether an ACA is an "insured depository institution" or "insured credit union" for 1026.35(b)(2)(vi).
- Whether part 617 reaches a rural home loan to a non-farmer.
- How 614.4070 applies to a rural home loan with no farm operation.
- NFIP coverage limits after the manual of April 2021.
- The annual YBS call report instructions, and Regulation B notice rules (12 CFR part 1002).
- Whether an approval letter is a "legally binding obligation" under 614.4350(b). The regulation does not say.
