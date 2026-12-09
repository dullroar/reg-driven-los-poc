# FCA credit structure: guarantees, organization facts, classification, HVCRE reclassification, risk rating, cost allocation

This note gives the rule text for six items that were deferred and are now in scope. The lender is a fictional Agricultural Credit Association (ACA) in Iowa. The Farm Credit Administration (FCA) regulates it. For each item the note says what a regulation requires an origination system to record or decide. It also says where no regulation prescribes the detail. Such a detail is an institution choice. The readers are coding agents that have no web access. The note is not legal advice.

Date read: 2026-12-09

## How to read this note

- Text in quotation marks is the exact text of the source, with straight quotation marks.
- "Inference of the author" marks a reading that the source does not state.
- "NOT VERIFIED" marks an item that the author did not read in an official source.
- "Institution choice" marks a detail that no regulation prescribes.
- UCS: Uniform Classification System. PD: probability of default. LGD: loss given default. HVCRE: high volatility commercial real estate. FSA: Farm Service Agency. NMLSR: Nationwide Mortgage Licensing System and Registry. LEI: Legal Entity Identifier. ULI: universal loan identifier. YBS: young, beginning and small farmers.

## Sources

| Item | URL |
| --- | --- |
| 12 CFR 1002.2, 1002.7, 1002.13, 1002.104, 1002.105, 1002.107 (Regulation B) | `https://www.ecfr.gov/api/versioner/v1/full/2026-12-04/title-12.xml?part=1002&section=1002.7` (same form for each section) |
| Comments to 1002.7 | same interface, `?part=1002&appendix=Supplement I to Part 1002` |
| 12 CFR 1003.2, 1003.3, 1003.4, 1003.5 (Regulation C) | same interface, `?part=1003&section=1003.4` |
| Appendix B and comments to part 1003 | same interface, `?part=1003&appendix=Appendix B to Part 1003` and `Supplement I to Part 1003` |
| 12 CFR part 1007 (Regulation G), 12 CFR 1026.36 | same interface, `?part=1007` and `?part=1026&section=1026.36` |
| 12 CFR parts 611, 612, 613, 614, 617, 618, 619, 620, 621 | same interface, `?part=614` and so on |
| 12 CFR 628.2, 628.32, 628.36, Appendix A to part 628 | same interface, `?part=628&section=628.2`, `?part=628&appendix=Appendix A to Part 628` |
| 7 CFR part 762 | `https://www.ecfr.gov/api/versioner/v1/full/2026-12-07/title-7.xml?part=762` |
| HVCRE final rule, 89 FR 25117 (2024-04-10), FR Doc 2024-07060 | `https://www.federalregister.gov/documents/2024/04/10/2024-07060/risk-weighting-of-high-volatility-commercial-real-estate-hvcre-exposures` |
| Technical amendments, 91 FR 3027 (2026-01-26), FR Doc 2026-01368 | `https://www.federalregister.gov/documents/2026/01/26/2026-01368/organization-loan-policies-and-operations-disclosure-to-shareholders-nondiscrimination-in-lending` |
| Effective date of the technical amendments, 91 FR 10956 (2026-03-06), FR Doc 2026-04419 | `https://www.federalregister.gov/documents/2026/03/06/2026-04419/organization-loan-policies-and-operations-disclosure-to-shareholders-nondiscrimination-in-lending` |
| Lending limits and concentration policy final rule, 76 FR 29992 (2011-05-24), FR Doc 2011-12771 | `https://www.federalregister.gov/documents/2011/05/24/2011-12771/loan-policies-and-operations-lending-and-leasing-limits-and-risk-management` |
| Loan performance categories final rule, 91 FR 46703 (2026-07-24), FR Doc 2026-15027 | `https://www.federalregister.gov/documents/2026/07/24/2026-15027/loan-performance-categories-and-financial-reporting` |
| FCA Uniform Call Report instructions, last updated June 2026 | `https://www.fca.gov/template-fca/bank/UCRCallRptInstructionsJune2026.pdf` |
| FCA Examination Manual EM-22.2, Risk Identification, published 6/14/2023 | `https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/22.2.pdf` |
| FCA examination guidance "Classifying Assets Using the UCS", last updated August 11, 2016 | `https://ww3.fca.gov/readingrm/exammanual/General%20Guidance/Classifying%20Assets%20Using%20the%20UCS.pdf` |
| FCA "FAQs About Risk Identification", page updated March 05, 2026 | `https://www.fca.gov/bank-oversight/guidance-faqs/risk-identification` |
| FCA Bookletter BL-040, revised December 29, 2023 | `https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf` |
| Third Quarter 2026 Quarterly Information Statement of the Farm Credit System, November 6, 2026 (Federal Farm Credit Banks Funding Corporation) | `https://www.farmcreditfunding.com/ffcb_live/current/InformationStatement.pdf` |

- The eCFR reported title 12 as up to date as of 2026-12-07, with the last amendment on 2026-12-04. The reader page of a section is `https://www.ecfr.gov/current/title-12/section-614.4358`. The author read the XML, not the reader pages.
- All official hosts answered. The author did not use law.cornell.edu or consumerfinance.gov.
- The Funding Corporation is the reporting entity of the Farm Credit System. It is not a government agency. Its statement is a System source, not an FCA source.
- Documents that the sources name but the author did not read: the Farm Credit System "Combined System Risk Rating Guidance"; the FCA data dictionary for reports of accounts and exposures (12 CFR 621.15); the FCA YBS call report instructions; the FCA Informational Memorandums of July 10, 1998 and May 2, 2012; 7 CFR 761.2; the Federal Register text of 91 FR 23605.

## 1. Guarantees, insurance and other credit enhancements

### What a regulation requires

**Regulation B, 12 CFR 1002.7(d): who may be required to sign.**

- 1002.7(d)(1): "Except as provided in this paragraph, a creditor shall not require the signature of an applicant's spouse or other person, other than a joint applicant, on any credit instrument if the applicant qualifies under the creditor's standards of creditworthiness for the amount and terms of the credit requested. A creditor shall not deem the submission of a joint financial statement or other evidence of jointly held assets as an application for joint credit."
- 1002.7(d)(2), unsecured credit and jointly owned property: the creditor "may require the signature of the other person only on the instrument(s) necessary, or reasonably believed by the creditor to be necessary, under the law of the state in which the property is located, to enable the creditor to reach the property being relied upon in the event of the death or default of the applicant."
- 1002.7(d)(3) applies to community property states. Iowa is not a community property state (general knowledge, NOT VERIFIED in this note).
- 1002.7(d)(4), secured credit: "a creditor may require the signature of the applicant's spouse or other person on any instrument necessary, or reasonably believed by the creditor to be necessary, under applicable state law to make the property being offered as security available to satisfy the debt in the event of default, for example, an instrument to create a valid lien, pass clear title, waive inchoate rights, or assign earnings."
- 1002.7(d)(5): "If, under a creditor's standards of creditworthiness, the personal liability of an additional party is necessary to support the credit requested, a creditor may request a cosigner, guarantor, endorser, or similar party. The applicant's spouse may serve as an additional party, but the creditor shall not require that the spouse be the additional party."
- 1002.7(d)(6): "A creditor shall not impose requirements upon an additional party that the creditor is prohibited from imposing upon an applicant under this section."
- 1002.2(e): "For purposes of § 1002.7(d), the term includes guarantors, sureties, endorsers, and similar parties." The term is "Applicant".
- Comment 7(d)(1)-2: "The term 'joint applicant' refers to someone who applies contemporaneously with the applicant for shared or joint credit. It does not refer to someone whose signature is required by the creditor as a condition for granting the credit requested."
- Comment 7(d)(1)-3: "A person's intent to be a joint applicant must be evidenced at the time of application. Signatures on a promissory note may not be used to show intent to apply for joint credit."
- Comment 7(d)(4)-1: "The creditor may not require the spouse to sign the note evidencing the credit obligation if signing only the mortgage or other security agreement is sufficient to make the property available to satisfy the debt in the event of default."
- Comment 7(d)(5)-3: "If the borrower's creditworthiness is reevaluated when a credit obligation is renewed, the creditor must determine whether an additional party is still warranted and, if not warranted, release the additional party."
- Comment 7(d)(6)-1: "A creditor may require the personal guarantee of the partners, directors, or officers of a business, and the shareholders of a closely held corporation, even if the business or corporation is creditworthy. The requirement must be based on the guarantor's relationship with the business or corporation, however, and not on a prohibited basis."
- Comment 7(d)(6)-2: "although a creditor may require all officers of a closely held corporation to personally guarantee a corporate loan, the creditor may not automatically require that spouses of married officers also sign the guarantee."
- 1002.7(e), insurance: "A creditor shall not refuse to extend credit and shall not terminate an account because credit life, health, accident, disability, or other credit-related insurance is not available on the basis of the applicant's age."

**Lending and leasing limit, 12 CFR 614.4350 to 614.4361.**

- 614.4353: "No direct lender association may make a loan to a borrower if the consolidated amount of all loans outstanding and undisbursed commitments to that borrower exceed 15 percent of the association's lending and leasing limit base."
- 614.4351(a): the base is "the total capital (tier 1 and tier 2) of the institution, as defined in § 628.2", with adjustments. 614.4351(b): "The lending limit base will be calculated on a monthly basis as of the preceding month end."
- 614.4350(c): "The term 'loan' includes loans and leases outstanding, obligated but undisbursed commitments to lend or lease, contracts of sale, notes receivable, other similar obligations, guarantees, and all types of leases." An institution "makes a loan" also "where any other person's liability is added to the outstanding loan, lease or commitment."
- 614.4350(d): "Primary liability means an obligation to repay that is not conditioned upon an unsuccessful prior demand on another party." 614.4350(e): "Secondary liability means an obligation to repay that only arises after an unsuccessful demand on another party."
- 614.4358(b): "The following loans when adequately documented in the loan file, may be excluded from loans to a borrower subject to the lending and leasing limit:"
  - (b)(1): "Any loan or portion of a loan that carries a full faith and credit performance guaranty or surety of any department, agency, bureau, board, commission, or establishment of the United States government, provided there is no evidence to suggest that the guaranty has become unenforceable and the institution can demonstrate that it is in compliance with the terms and conditions of the guaranty."
  - (b)(2): "Any loan or portion of a loan guaranteed by a Farm Credit System institution, pursuant to the provisions of § 614.4345 on guaranty agreements. This exclusion does not apply to the institution providing the guaranty."
  - (b)(3): "Any loan or portion of a loan that is secured by bonds, notes, certificates of indebtedness, or Treasury bills of the United States or by other obligations guaranteed as to principal and interest by the United States government, provided the loans are fully secured by the current market value of such obligations." If the market value falls below the loan balance and the limit is then exceeded, "the institution shall have 5 business days to bring the loan into conformance".
  - (b)(4) to (b)(6) exclude interests sold without recourse and certain Farmer Mac pool sales.
- 614.4359(a)(1)(i), attribution by liability: "The borrower has primary or secondary liability on a loan made to the related borrower. The amount of such loan attributable to the borrower is limited to the amount of the borrower's liability."
- 614.4359(a)(1)(ii): "This section does not require attribution of a guarantee taken out of an abundance of caution. To qualify for the abundance of caution exception to the requirements of this subpart, the institution must document in the loan file that the loan, when evaluated under the loan underwriting standards adopted pursuant to § 614.4150 of this part without considering the guarantee, would support the credit decision under the same basic terms and conditions."
- 614.4359(a)(2) and (a)(3) attribute also for financial interdependence (the borrower supplies "50 percent or more of the related borrower's annual gross receipts", or operations are commingled) and for control (50 percent of the stock, or 25 percent of the voting stock plus one more condition).
- 614.4359(b): "Each institution shall make provisions for appropriately designating loans to a related borrower that are combined with the borrower's loan and attributed to the borrower".
- 614.4360(a): each loan "shall be in compliance with the lending and leasing limit on the date the loan is made, and at all times thereafter."

**Capital rule, 12 CFR part 628.**

- 628.2, "Guarantee means a financial guarantee, letter of credit, insurance, or other similar financial instrument (other than a credit derivative) that allows one party (beneficiary) to transfer the credit risk of one or more specific exposures (reference exposure) to another party (protection provider)."
- 628.2, "Eligible guarantee means a guarantee from an eligible guarantor that: (1) Is written; (2) Is either: (i) Unconditional; or (ii) A contingent obligation of the U.S. Government or its agencies, the enforceability of which is dependent upon some affirmative action on the part of the beneficiary of the guarantee or a third party (for example, meeting servicing requirements); (3) Covers all or a pro rata portion of all contractual payments of the obligated party on the reference exposure; (4) Gives the beneficiary a direct claim against the protection provider; (5) Is not unilaterally cancelable by the protection provider for reasons other than the breach of the contract by the beneficiary; (6) Except for a guarantee by a sovereign, is legally enforceable against the protection provider in a jurisdiction where the protection provider has sufficient assets against which a judgment may be attached and enforced; (7) Requires the protection provider to make payment to the beneficiary on the occurrence of a default (as defined in the guarantee) of the obligated party on the reference exposure in a timely manner without the beneficiary first having to take legal actions to pursue the obligor for payment; and (8) Does not increase the beneficiary's cost of credit protection on the guarantee in response to deterioration in the credit quality of the reference exposure."
- 628.2, "Eligible guarantor means: (1) A sovereign, the Bank for International Settlements, the International Monetary Fund, the European Central Bank, the European Commission, a Federal Home Loan Bank, Federal Agricultural Mortgage Corporation (Farmer Mac), a multilateral development bank (MDB), a depository institution, a bank holding company, a savings and loan holding company, a credit union, a foreign bank, or a qualifying central counterparty; or (2) An entity (other than a special purpose entity): (i) That at the time the guarantee is issued or anytime thereafter, has issued and outstanding an unsecured debt security without credit enhancement that is investment grade; (ii) Whose creditworthiness is not positively correlated with the credit risk of the exposures for which it has provided guarantees; and (iii) That is not an insurance company engaged predominately in the business of providing credit protection (such as a monoline bond insurer or re-insurer)."
- Inference of the author: a natural person, a spouse, a farm partner or a closely held farm company is not an eligible guarantor. A personal guarantee does not change the risk weight.
- 628.36(a)(1): "A System institution may recognize the credit risk mitigation benefits of an eligible guarantee or eligible credit derivative by substituting the risk weight associated with the protection provider for the risk weight assigned to an exposure".
- 628.36(c)(1), full coverage: the institution may substitute "the risk weight applicable to the guarantor".
- 628.36(c)(2), partial coverage: "the System institution must treat the hedged exposure as two separate exposures (protected and unprotected)".
- 628.36(d) and (f): the institution must adjust the covered amount for a maturity mismatch and for a currency mismatch. A mitigant with a maturity mismatch "may be recognized only if its original maturity is greater than or equal to 1 year and its residual maturity is greater than 3 months."
- 628.32(a)(1)(i)(B): a 0-percent risk weight applies to "The portion of an exposure that is directly and unconditionally guaranteed by the U.S. Government, its central bank, or a U.S. Government agency."
- 628.32(a)(1)(ii): "A System institution must assign a 20-percent risk weight to the portion of an exposure that is conditionally guaranteed by the U.S. Government, its central bank, or a U.S. Government agency."
- 628.32(f)(1): a 100-percent risk weight applies to "Borrower loans such as agricultural loans and consumer loans".
- No text that the author read says if an FSA guarantee is "unconditional" (0 percent) or "conditional" (20 percent). 7 CFR 762.103(b) says the guarantee "cannot be enforced by the lender" to the extent that the loss results from negligent servicing and three other lender violations. That points to "conditionally guaranteed". The answer is NOT VERIFIED.

**Other FCA text on collateral and enhancements.**

- 12 CFR 614.4150 has no word on guarantees. It requires written policies that prescribe "(d) Requirements for collateral and methods for its administration" and "(i) ... documentation for each loan transaction of compliance with the loan underwriting standards or the compensating factors or extenuating circumstances that establish repayment of the loan notwithstanding the failure to meet any one or more loan underwriting standard."
- 12 CFR 614.4200(b)(1): no funds may be advanced on a long-term real estate mortgage loan "if the outstanding loan balance after the advance would exceed 85 percent (or 97 percent as provided in section 1.10(a) of the Act) of the appraised value of the real estate, except that a loan on which private mortgage insurance is obtained may exceed 85 percent of the appraised value of the real estate to the extent that the loan amount in excess of 85 percent is covered by such insurance."
- 12 CFR 621.2, "Adequately secured" includes "(2) The guarantee of a financially responsible party in an amount sufficient to repay the loan's outstanding principal and accrued interest."
- 12 CFR 614.4165(d)(1)(ii)(A) names "loan guarantee programs, fee waivers, or other credit enhancements" as examples for a YBS program.
- 12 CFR 618.8040(a): an association may sell credit life and credit disability insurance "on an optional basis". 618.8040(b)(9): "No bank or association shall, directly or indirectly, condition the extension of credit or provision of other service on the purchase of insurance sold or endorsed by a bank or association." The association "shall present a written notice that the service is optional. The notice shall be in prominent type and separately signed by the member or borrower." 618.8040(b)(5): "All costs to members and borrowers for insurance services provided shall be disclosed separately from interest charges." 618.8040(b)(7): term or credit life insurance may not be "in excess of total loan commitments".
- 12 CFR 1026.36(i)(1), for consumer credit secured by a dwelling: "A creditor may not finance, directly or indirectly, any premiums or fees for credit insurance".
- Call Report Schedule RC.1 item 1(d) reports loans with guarantees in four groups: Federal, State and Local, Farmer Mac, Other. The amount is "principal only, net of participations sold, and include both the guaranteed and unguaranteed portions of the loan."

**FSA guarantees, 7 CFR part 762, in one paragraph.** 762.129(a): "The percent of guarantee will not exceed 90 percent based on the credit risk to the lender and the Agency both before and after the transaction. The Agency will determine the percentage of guarantee." Exceptions give 95 percent (for example a farm ownership or operating loan "made to a qualified beginning farmer") and 80 percent for conservation loans. 762.130(c)(1): "The lender must meet all of the conditions specified in the conditional commitment to secure final Agency approval of the guarantee." 762.130(d) requires a lender certification, a lender's agreement, a closing report and the guarantee fee before the guarantee issues. 762.130(f) names the "loan guarantee" as a document that can be replaced. 762.103(a): "The loan guarantee constitutes an obligation supported by the full faith and credit of the United States." So two records exist: the conditional commitment and the loan guarantee.

### What no regulation prescribes

- The types of credit enhancement that the institution accepts, and the code list for them. Institution choice.
- When the institution's "standards of creditworthiness" make a guarantor "necessary" (1002.7(d)(5)). The standards belong to the institution (614.4150). Regulation B only forbids the spouse as the required party.
- The form of a personal guarantee (payment or collection, limited or unlimited). The FCA FAQ 21 lists these as factors of judgment. It is guidance.
- If Iowa law needs a spouse's signature on a security instrument. Regulation B points to "applicable state law". The author did not read Iowa law. NOT VERIFIED.
- Crop, hazard or life insurance as a loan condition. No FCA rule that the author read requires them for a loan without an FSA guarantee. Flood insurance has its own rules (12 CFR 614 subpart S) and is outside this note.

### Data an origination system needs

| Data item | Cite |
| --- | --- |
| For each signer: role (applicant, joint applicant, cosigner, guarantor, security-only signer) | 1002.7(d)(1), (d)(4), (d)(5) |
| Evidence of intent to apply jointly, made at application | comment 7(d)(1)-3 |
| Reason an additional party was necessary; flag that the spouse was not required as that party | 1002.7(d)(5) |
| For a guarantor: liability type (primary, secondary), amount or percent of liability | 614.4350(d), (e); 614.4359(a)(1)(i) |
| "Abundance of caution" flag with the documented finding | 614.4359(a)(1)(ii) |
| Guarantor type (United States agency, Farm Credit System institution, Farmer Mac, state or local agency, other entity, natural person) | 614.4358(b); 628.2; Call Report RC.1 item 1(d) |
| Guaranteed percent and guaranteed amount | 614.4358(b)(1); 628.36(c)(2); 7 CFR 762.129 |
| Written (yes or no); unconditional or contingent; covers all or a pro rata share; maturity date; currency | 628.2 "Eligible guarantee"; 628.36(d), (f) |
| Evidence that the guaranty is enforceable and its terms are met | 614.4358(b)(1) |
| FSA conditional commitment (date, conditions) and loan guarantee (date, percent) | 7 CFR 762.130(c), (d), (f) |
| Private mortgage insurance amount, when the loan exceeds 85 percent of appraised value | 614.4200(b)(1) |
| Optional credit insurance: signed optional-purchase notice, cost shown apart from interest | 618.8040(b)(5), (b)(9) |

## 2. Originating institution, branch and loan officer

### What a regulation requires

**Institution.**

- 12 CFR 1003.4(a)(1)(i) is the ULI. It "(A) Begins with the financial institution's Legal Entity Identifier (LEI)". (B) "Follows the LEI with up to 23 additional characters". (C) "Ends with a two-character check digit".
- 12 CFR 1003.5(a)(3)(vii) is the LEI as a submission item: "Its Legal Entity Identifier (LEI) as described in § 1003.4(a)(1)(i)(A)."
- 12 CFR 614.4470(a): loans to a director or an employee of the association need the prior approval "of the bank supervising the association in which the loan application originates". So the originating association is a fact that a rule uses.
- 12 CFR 614.4325 defines "Lead lender" and "Participating institution" for loans that more than one lender holds.

**Loan officer.**

- 12 CFR 1003.4(a)(34): "For a covered loan or application, the unique identifier assigned by the Nationwide Mortgage Licensing System and Registry for the mortgage loan originator, as defined in Regulation G, 12 CFR 1007.102, or Regulation H, 12 CFR 1008.23, as applicable."
- Comment 4(a)(34)-2: "In the event that the mortgage loan originator is not required to obtain and has not been assigned an NMLSR ID, a financial institution complies with § 1003.4(a)(34) by reporting that the requirement is not applicable." Also: "If a mortgage loan originator has been assigned an NMLSR ID, a financial institution complies with § 1003.4(a)(34) by reporting the mortgage loan originator's NMLSR ID regardless of whether the mortgage loan originator is required to obtain an NMLSR ID for the particular transaction".
- Comment 4(a)(34)-3: with more than one originator, report "the NMLSR ID of the individual mortgage loan originator with primary responsibility for the transaction as of the date of action taken". "A financial institution that establishes and follows a reasonable, written policy for determining which individual mortgage loan originator has primary responsibility ... complies".
- "Exempt": 1003.3(d)(1)(iii) puts 1003.4(a)(34) in the "Optional data". 1003.3(d)(2) and (d)(3) give the partial exemption only to "an insured depository institution or insured credit union". Inference of the author: an ACA cannot report "Exempt" for this field. It reports the identifier or "NA".
- Regulation G, 12 CFR 1007.101(c)(1)(v), covers "Farm Credit System lending institutions that actually originate residential mortgage loans". 1007.103(a)(1): "Each employee of a covered financial institution who acts as a mortgage loan originator must register with the Registry, obtain a unique identifier, and maintain this registration". 1007.101(c)(2)(i) excepts an employee who was never registered "if during the past 12 months the employee acted as a mortgage loan originator for 5 or fewer residential mortgage loans." 1007.105(b): the originator gives the identifier to a consumer "(1) Upon request; (2) Before acting as a mortgage loan originator; and (3) Through the originator's initial written communication with a consumer".
- 12 CFR 1026.36(g)(1), for "a consumer credit transaction secured by a dwelling": the loan documents must show the organization's "name and NMLSR ID, if the NMLSR has provided it an NMLSR ID" and "The name of the individual loan originator (as the name appears in the NMLSR) with primary responsibility for the origination and, if the NMLSR has provided such person an NMLSR ID, that NMLSR ID." The documents are "(i) The credit application; (ii) The disclosures required by § 1026.19 (e) and (f); (iii) The note or loan contract; and (iv) The security instrument."
- 12 CFR 614.4150(e): written policies must prescribe "Loan approval delegations and requirements for reporting to the board".
- 12 CFR 618.8430(a): the internal control policy must give "Direction to management which assigns responsibility for the internal control function (financial, credit, credit review, collateral, and administrative) to an officer (or officers) of the institution."
- 12 CFR 612.2150(a)(1): "Do not participate in deliberations on, or the determination of, any matter affecting your financial interest either directly or indirectly."
- Inference of the author: to apply delegations and conflict rules, the system must record who took the application and who approved it. No FCA rule names a "loan officer" field.

**Method of collection of monitoring information.**

- 12 CFR 1002.13(a)(1) applies to credit "primarily for the purchase or refinancing of a dwelling occupied or to be occupied by the applicant as a principal residence, where the extension of credit will be secured by the dwelling". 1002.13(b): "If the applicant(s) chooses not to provide the information or any part of it, that fact shall be noted on the form. The creditor shall then also note on the form, to the extent possible, the ethnicity, race, and sex of the applicant(s) on the basis of visual observation or surname."
- 12 CFR 1003.4(a)(10)(i): "Ethnicity, race, and sex, and whether this information was collected on the basis of visual observation or surname".
- Appendix B to part 1003, paragraph 10: "If the applicant chooses not to provide the information for an application taken in person, note this fact on the collection form and then collect the applicant's ethnicity, race, and sex on the basis of visual observation or surname." Only aggregate categories may be used then.
- Paragraph 3: "If you accept an application through electronic media with a video component, you must treat the application as taken in person."
- Paragraph 11: for mail, internet or telephone, report "information not provided by applicant in mail, internet, or telephone application."
- Paragraph 12: if an applicant who began by mail, internet or telephone "meets in person with you to complete the application, you must request the applicant's ethnicity, race, and sex."
- Paragraph 4: "if a covered loan or application includes a guarantor, you do not report the guarantor's ethnicity, race, and sex."
- Paragraph 7: "not applicable" when the applicant "is not a natural person".
- So the channel of the application (in person, video, mail, internet, telephone) is a required fact.

**Branch.**

- No FCA regulation defines a "branch" data item for a loan or an application. In parts 611 to 621 the word appears once, in 611 ("branch offices" in a list of merger effects). It is not a definition.
- 12 CFR 1003.2(c)(2) defines "Branch office" for a nondepository institution: "Any office of a for-profit mortgage-lending institution (other than a bank, savings association, or credit union) that takes applications from the public for covered loans." Regulation C uses the term for coverage and location tests. The loan/application register has no branch field.
- Comment 4(a)(1)(i)-1: "A financial institution with multiple branches must ensure that its branches do not use the same ULI to refer to multiple covered loans or applications."
- The FCA Call Report instructions (not a regulation) require a Branch Office Directory for the institution: "Institutions are required to review and update their profile at least once every quarter. Please make every effort to add the counties served by each branch". The input screen has a "Lending Branch" yes or no item. This is an institution-level directory. It is not a loan-level item.

### What no regulation prescribes

- A branch code on an application, the branch code list, and the rule that assigns an application to a branch. Institution choice.
- A loan officer identifier for a loan that is not secured by a dwelling. Institution choice, driven by the delegation policy (614.4150(e)).
- The written policy that picks the originator with "primary responsibility". Institution choice within comment 4(a)(34)-3.

### Data an origination system needs

| Data item | Cite |
| --- | --- |
| Institution LEI (20 characters) | 1003.4(a)(1)(i)(A); 1003.5(a)(3)(vii) |
| Originating association of the application | 614.4470(a) |
| Lead lender or participating institution role, when the loan is shared | 614.4325 |
| Individual originator name as in the NMLSR, and NMLSR ID or "NA" | 1003.4(a)(34); comment 4(a)(34)-2; 1026.36(g)(1)(ii) |
| Organization NMLSR ID, if one exists | 1026.36(g)(1)(i) |
| Originator with primary responsibility as of the action taken date | comment 4(a)(34)-3 |
| Application channel (in person, video, mail, internet, telephone) | Appendix B to part 1003, paragraphs 1, 3, 10, 11, 12 |
| Flag: ethnicity, race, sex collected by visual observation or surname | 1003.4(a)(10)(i); 1002.13(b) |
| Approver identity and delegated authority used | 614.4150(e); 618.8430(a) |
| Conflict flag: originator or approver has a financial interest | 612.2150(a)(1); 614.4470(b) |
| Branch (optional, institution code) | none; Call Report Branch Office Directory for the code list only |

## 3. Industry, commodity and business activity classification

### What a regulation requires

- 12 CFR 614.4362: "The board of directors of each title I, II, and III System institution must adopt and ensure implementation of a written policy to effectively measure, limit and monitor exposures to concentration risks resulting from the institution's lending and leasing activities."
- 614.4362(a): "The policy must include: (1) A purpose and objective; (2) Clearly defined and consistently used terms; (3) Quantitative methods to measure and limit identified exposures to significant and reasonably foreseeable loan and lease concentration risks (as set forth in paragraph (b) of this section); and (4) Internal controls that delineate authorities delegated to management, authorities retained by the board, and a process for addressing exceptions and reporting requirements."
- 614.4362(b)(1): "At a minimum, the quantitative methods included in the policy must measure and limit identified exposures to significant and reasonably foreseeable concentration risks emanating from: (i) A single borrower; (ii) A single-industry sector; (iii) A single counterparty; or (iv) Other lending activities unique to the institution because of its territory, the nature and scope of its activities and its risk-bearing capacity."
- 614.4362(b)(2): "Such risk factors could include borrower risk ratings, the institution's relationship with the borrower, the borrower's knowledge and experience, loan structure and purpose, type or location of collateral (including loss given default ratings), loans to emerging industries or industries outside of an institution's area of expertise, out-of-territory loans, counterparties, or weaknesses in due diligence practices."
- The rule sets no number for a concentration limit.
- The preamble, 76 FR 29992 at 29996, answers a comment that the rule does not define "single-industry sector": "the regulation gives institutions wide latitude to define terms, such as 'industry sectors' according to their best business judgment and based on the familiarity with the types of agriculture in their territories."
- 12 CFR 620.5(a)(8): the annual report must discuss "Any concentrations of more than 10 percent of its assets in particular commodities or particular types of agricultural activity or business, and the institution's dependence, if any, upon a single customer, or a few customers".
- 12 CFR 614.4150(g)(3): underwriting standards must "consider the nature and type of credit risk, amount of the loan, and enterprises being financed".
- The Call Report classifies loans by type, not by commodity. Schedule RC.1 item 1(a): "For Call Reporting purposes, loans are categorized by 9 types, with additional breakout of two categories into sub-groups and a separate category for lease financing." The captions are: Production agriculture (Real estate mortgage; Production and intermediate term); Agribusiness (Loans to cooperatives; Processing and marketing; Farm related business); Communication; Energy; Water/waste disposal; Rural residential real estate; International; Lease receivables; Direct loans to associations (banks only); Discounted loans to OFIs (banks only); Other loans. "Multiple purpose transactions should be reported under the loan type that represents the largest dollar volume of principal outstanding." The amount in "Other loans" "should be immaterial".
- Schedule RC-F2 reports the same loan types by UCS class (see item 5).
- 12 CFR 614.4165 requires a YBS program with quarterly reporting to the board. Bookletter BL-040 (revised) defines the three groups: "Young: ... 35 years old or younger as of the date the loan is originally made." "Beginning: ... 10 years or less of farming, ranching, or aquatic experience as of the date the loan is originally made." "Small: ... normally generates less than $350,000 in annual gross cash farm income of agricultural or aquatic products." BL-040 is about YBS. It has no commodity list.
- 12 CFR 621.15(a)(1) requires a quarterly "report of its accounts and exposures" under "the instructions prescribed by the Farm Credit Administration". The author did not find the data dictionary on a public page. If it has a commodity or industry code field is NOT VERIFIED.
- Regulation B subpart B does not apply. 12 CFR 1002.107(a)(15) requires "A 3-digit North American Industry Classification System (NAICS) code for the applicant". But 1002.105(b) reads: "Covered financial institution means a financial institution, other than a Farm Credit System lender". 1002.104(b)(8) also excludes "Agricultural lending". The eCFR credits both to 91 FR 23605 (May 1, 2026).
- Regulation C classifies purpose, not industry. 1003.3(c)(9) excludes a loan "used primarily for agricultural purposes". 1003.4(a)(38) reports if a loan is "made primarily for a business or commercial purpose".

### What no regulation prescribes

- A code list for industry or commodity. No regulation text or Call Report instruction that the author read names NAICS or SIC. Institution choice.
- The definition of "single-industry sector" and the level of detail (for example corn and soybeans as one sector or two). Institution choice, per the preamble.
- The rule that picks one primary commodity for a borrower with several enterprises. Institution choice.
- The limits. The policy must have "Quantitative methods". The institution sets the numbers.

### Data an origination system needs

| Data item | Cite |
| --- | --- |
| Call Report loan type (one of the captions above) | Call Report RC.1 item 1(a); 12 CFR 621.12, 621.13 |
| Primary commodity or industry sector of the borrower (institution code list) | 614.4362(b)(1)(ii); 620.5(a)(8) |
| Enterprises financed by the loan | 614.4150(g)(3) |
| Exposure of the sector against the policy limit, at decision time | 614.4362(a)(3) |
| Exception to a concentration limit: approver and reason | 614.4362(a)(4) |
| YBS facts: age, years of experience, annual gross cash farm income, as of the date the loan is originally made | 614.4165; BL-040 |
| Agricultural purpose flag; business or commercial purpose flag | 1003.3(c)(9); 1003.4(a)(38) |

## 4. HVCRE reclassification

### What a regulation requires

The definition is in 12 CFR 628.2. FCA added it by the final rule at 89 FR 25117 (April 10, 2024), effective 2025-01-01. The eCFR source note for 628.2 ends at "89 FR 25129, Apr. 10, 2024". No later rule changed the definition.

The Federal Register document of 2026-01-26 (91 FR 3027) is a "Final rule; Technical Amendments". It became effective on February 25, 2026 (91 FR 10956). In part 628 it changed only Table A of Appendix A. Its preamble says the table "incorrectly aligns the line items of 'Improved property,' and 'Owner-occupied 1- to 4-family and home equity,' as subsets" of Construction, and "footnote number two appears before the number '85.'" It also says: "These technical corrections are non-substantive."

**Definition, paragraph (1).** "A credit facility secured by land or improved real property that, prior to being reclassified by the System institution as a non-HVCRE exposure pursuant to paragraph (6) of this definition: (i) Primarily finances, has financed, or refinances the acquisition, development, or construction of real property; (ii) Has the purpose of providing financing to acquire, develop, or improve such real property into income producing real property; and (iii) Is dependent upon future income or sales proceeds from, or refinancing of, such real property for the repayment of such credit facility."

**Exclusions, paragraphs (2) to (4).** An HVCRE exposure does not include a credit facility that finances:

1. (2)(i)(A) "One- to four-family residential properties, provided that the dwelling (including attached components such as garages, porches, and decks) represents at least 50 percent of the total appraised value of the collateral secured by the first or subsequent lien." A facility that solely finances "improvements such as the laying of sewers, water pipes, and similar improvements to land" does not qualify.
2. (2)(i)(B) is "[Reserved]".
3. (2)(i)(C) "Agricultural land, as defined in § 619.9025 of this chapter, or real estate used as an integral part of an aquatic operation. This provision applies only to financing for the agricultural and aquatic needs of bona fide farmers, ranchers, and producers and harvesters of aquatic products under § 613.3000 of this chapter. This provision does not apply to loans for farm property construction and land development purposes".
4. (2)(ii) "The acquisition or refinance of existing income-producing real property secured by a mortgage on such property, if the cash flow being generated by the real property is sufficient to support the debt service and expenses of the real property, in accordance with the System institution's applicable loan underwriting criteria for permanent financings".
5. (2)(iii) "Improvements to existing income producing improved real property secured by a mortgage on such property", with the same cash flow condition.
6. (2)(iv) "Commercial real property projects in which: (A) The loan-to-value ratio is less than or equal to the applicable loan-to-value limit set forth in Appendix A to this part; (B) The borrower has contributed capital of at least 15 percent of the real property's appraised, 'as completed' value to the project." The contribution may be "(1) Cash; (2) Unencumbered readily marketable assets; (3) Paid development expenses out-of-pocket; or (4) Contributed real property or improvements". And "(C) The borrower contributed the amount of capital required ... before the System institution advances funds (other than the advance of a nominal sum made in order to secure the System institution's lien against the real property) under the credit facility, and such minimum amount of capital contributed by the borrower is contractually required to remain in the project until the HVCRE exposure has been reclassified".
7. (2)(v) "Loans originated for less than $500,000."
8. (3) "An HVCRE exposure does not include any loan made prior to January 1, 2025."
9. (4) "An HVCRE exposure does not include a credit facility reclassified as a non-HVCRE exposure under paragraph (6) of this definition."

Paragraph (5) values contributed real property at its appraised value under subpart F of part 614. Paragraph (7) is "[Reserved]".

**Appendix A, Table A, as corrected (percent).** Raw Land 65. Land development 75. Construction: Commercial, multifamily, and other non-residential 80; 1- to 4-family residential 85. Improved property 85. Owner-occupied 1- to 4-family and home equity 85. Footnote 2: "If a loan is covered by private mortgage insurance, the loan-to-value (LTV) may exceed 85 percent to the extent that the loan amount in excess of 85 percent is covered by the insurance. If a loan is guaranteed by Federal, State, or other governmental agencies, the LTV limit is 97 percent." For a loan that funds several phases, "the appropriate loan-to-value limit is the limit applicable to the final phase of the project funded by the loan".

**Reclassification, paragraph (6).** "Reclassification as a non-HVCRE exposure: For purposes of this HVCRE exposure definition and with respect to a credit facility and a System institution, a System institution may reclassify an HVCRE exposure as a non-HVCRE exposure upon: (i) The substantial completion of the development or construction of the real property being financed by the credit facility; and (ii) Cash flow being generated by the real property being sufficient to support the debt service and expenses of the real property, in accordance with the System institution's applicable loan underwriting criteria for permanent financings."

- Both conditions must be true. The word is "may". Reclassification is an act of the institution. It is not automatic.

**Risk weight.**

- Before: 628.32(j): "A System institution must assign a 150-percent risk weight to an HVCRE exposure."
- After: the definition does not state the new weight. The exposure takes the weight of its class under 628.32. For a borrower loan that is 628.32(f)(1): "a System institution must assign a 100-percent risk weight to all its corporate exposures." The preamble agrees: "the HVCRE risk weight no longer applies once the project is reclassified as non-HVCRE", and such exposures were "risk weighted at 100-percent as corporate exposures under § 628.32(f)(1)" before the rule.
- A guaranteed portion keeps its lower weight. Preamble: "The guaranteed portion of these loans will continue to receive a reduced risk weight in accordance with FCA's capital rules and will not be subject to the 150 percent risk weight for HVCRE exposures."

**Evidence that the preamble expects (89 FR 25117).**

- "As stated in the proposed rule, institutions should defer to their loan underwriting criteria for permanent financings when determining if an HVCRE exposure is generating sufficient cash flow to support the debt service and expenses of the real property. FCA does not have an expectation for a specific period following project completion to demonstrate adequate cash flows. Such a criterion should be clearly stated in an institution's loan underwriting standards. Similarly, the Agency is not specifying in the final rule how to calculate cash flows. Regardless of how cash flow information is presented by a borrower, the institution should have processes in place to adequately analyze and project cash flows."
- "Each System institution should have prudent, clear, and measurable underwriting standards, which we may review through the examination process."
- When to classify: "The determination of whether a credit facility is an HVCRE exposure is made on new exposures only. New exposures determined not to be HVCRE after initial evaluation do not need to be evaluated again as HVCRE exposures. New exposures include loan originations, modifications, and project alterations that materially change the underwriting of the credit facility (such as increases to the loan amount, changes to the size and scope of the project, or removing all or part of the 15 percent minimum capital contribution in a project)."
- "Secured by" test: the facility is secured by land or improved real property "if the estimated value of the real estate collateral at origination (after deducting all senior liens held by others) is greater than 50 percent of the principal amount of the loan at origination."
- Farm buildings: "farm building construction projects where repayment of the credit facility will be from ongoing farming operations do not meet the third criterion of the proposed HVCRE definition and would not be subject to the increased risk weight."
- Revolving loans: when "more than 50 percent of the proposed use of the revolver funds is for acquisition, development, or construction of real property, the entire revolver would be subject to the HVCRE definition" if the other criteria are met.

### What no regulation prescribes

- The meaning of "substantial completion" and the document that proves it (for example a certificate of occupancy or a final inspection). The rule and the preamble name no document. Institution choice.
- The cash flow measure, its threshold (for example a debt service coverage ratio) and the period observed. These come from the institution's "underwriting criteria for permanent financings". Institution choice.
- Who may approve a reclassification. Institution choice under 614.4150(e).

### Data an origination system needs

| Data item | Cite |
| --- | --- |
| Loan made date and original amount | 628.2 HVCRE (2)(v), (3) |
| The three criteria of paragraph (1), each as yes or no, with the repayment source | 628.2 HVCRE (1) |
| Real estate collateral value at origination, net of senior liens of others | preamble, "secured by" test |
| Exclusion applied (one code per exclusion above), or none | 628.2 HVCRE (2) to (4) |
| For exclusion (2)(iv): loan category, loan-to-value ratio, "as completed" value, contributed capital by form, date contributed, covenant that the capital stays | 628.2 HVCRE (2)(iv); Appendix A |
| HVCRE status (HVCRE, non-HVCRE, reclassified) and risk weight | 628.32(j); 628.32(f)(1) |
| Reclassification record: date, evidence of substantial completion, cash flow analysis, the permanent financing criterion applied, approver | 628.2 HVCRE (6); 614.4150(e) |
| Re-evaluation trigger: a modification that materially changes the underwriting | preamble |

## 5. Credit risk rating scale

### What a regulation requires

- No section of the Code of Federal Regulations lists the UCS classes or a rating scale. 12 CFR part 621 does not state them. Part 621 sets performance categories. 621.6, as amended at 91 FR 46706 (effective August 24, 2026), has three: "Nonaccrual loans", "Loans 90 days past due still accruing interest" and "Other property owned". The rule removed formally restructured loans. 621.10(a)(4): "Review the loan portfolio at least quarterly to ensure that all high-risk loans have been assigned the appropriate performance category".
- The regulatory hook for classification is 12 CFR 618.8430(c)(2). The internal control policy must include "Asset quality classification standards to be utilized in accordance with a standardized classification system consistent among associations within a district and their funding Farm Credit Bank or agricultural credit bank."
- 614.4362(b)(2) names "borrower risk ratings" and "loss given default ratings" as risk factors for concentration limits.
- The Call Report instructions state the five classes. Schedule RC-F2: "The classification system predominately used by System institutions is the Uniform Classification System (UCS). UCS credit classifications are assigned on the basis of certain risk factors and include the following five categories: Acceptable, Special Mention (also referred to as Other Assets Especially Mentioned or OAEM), Substandard, Doubtful, and Loss. Assets classified Substandard, Doubtful, and Loss are considered adversely classified assets; assets classified less than fully Acceptable are considered criticized assets. Assets may also be assigned more than one classification when portions of the asset clearly meet different classification standards. A detailed description and application of each classification category can be found in the FCA Examination Manual."
- Also RC-F2: "an institution should align its credit classification categories as is necessary to best fit within the framework of the UCS." And: "any loans not yet classified as of the report date should be included with those classified as Acceptable."
- Schedule RC-F3: "Report the total volume of all applicable assets stratified on the assigned Probability of Default (PD) risk rating (rows) and Loss Given Default (LGD) risk rating (columns) as of the reporting date." And: "Refer to the Farm Credit System's Combined System Risk Rating Guidance for definitions of the 14-point PD risk rating scale and the six-tier LGD risk rating scale. (In general, the PD rating reflects a borrower's probability of default and the LGD rating reflects the anticipated loss exposure on a specific obligation assuming a default occurs.)"
- So the Call Report needs, for each loan, a UCS class, a PD rating on the 14-point scale and an LGD rating on the six-tier scale.
- The FCA definitions are in "Classifying Assets Using the UCS" (guidance). Short forms:
  - Acceptable: "noncriticized assets typically characterized by sound financial condition and repayment capacity, adequate collateral, appropriate loan structure and conditions, and no character concerns."
  - Special Mention: "has potential weaknesses that deserve management's close attention."
  - Substandard: "inadequately protected by the borrower's repayment capacity, equity, or collateral pledged. Assets so classified must have a well-defined weakness or weaknesses that jeopardize normal collection of the debt."
  - Doubtful: "all the weaknesses inherent in assets classified Substandard with the added characteristic that the weaknesses make collection or liquidation in full, on the basis of currently existing facts, conditions, and values, highly questionable and improbable."
  - Loss: "considered uncollectible and of such little value that their continuance as bankable assets is not warranted."
- FCA has not adopted the 14-point scale. EM-22.2: "The System maintains a two-dimensional risk rating process ... While FCA has not adopted this risk rating process, it provides a sound basis for identifying and measuring credit risk if consistently and properly implemented." And: "While FCA does not require adoption of the System guidance, board policies should reflect an appropriate level of consistency with the System guidance." And: "PD definitions must be consistent with System guidance".
- EM-22.2 on the mapping: "Because PDs and UCS classifications are highly correlated, PDs can generally be mapped directly to a UCS classification that would correlate with FCA's UCS definitions. However, some loans, such as higher-risk loans with a guarantee against loss, could have a less favorable PD that would not directly map to an Acceptable UCS classification. In these and other similar instances, the institution's mapping processes should ensure that UCS classifications are accurately reported."
- FCA FAQ 17: loans with government guarantees of payment "receive a PD of 1 and LGD of A". Loans with government guarantees of collection "are assigned a PD based on the merits of the asset on a standalone basis". "In practice, a loan having a government guarantee of collection or LTSPC could be classified Acceptable yet have a PD of 10 or worse." For FSA guarantees "the LGD will typically be A, B, C, or D."
- FCA FAQ 16: "loans with U.S. government guarantees or an LTSPC are usually classified Acceptable."

**Mapping of the 14 points to the UCS.**

| PD rating | UCS class | Source and status |
| --- | --- | --- |
| 1 to 9 | Acceptable | System statement: the scale "provides for nine acceptable, one other especially mentioned, two substandard, one doubtful and one loss category", and "The probability of default rate between one and nine of the acceptable categories is very narrow". System source, not FCA. |
| 10 | Special Mention (OAEM) | FCA FAQ 24: "A Special Mention loan (PD 10)". Verified in an FCA source. |
| 11 | Substandard (viable) | FCA FAQ 24: "any loan assigned a PD 11 or worse should be evaluated for financial difficulty". The System statement says "Substandard classification is divided between viable and non-viable". The label "viable" for 11 is an inference of the author. NOT VERIFIED from an official source. |
| 12 | Substandard (nonviable) | FCA FAQ 22: "substandard, nonviable loans (i.e., PD 12)". Verified in an FCA source. |
| 13 | Doubtful | Inference of the author from the order in the System statement. NOT VERIFIED from an official source. |
| 14 | Loss | Inference of the author from the order in the System statement. NOT VERIFIED from an official source. |

- The document that defines the scale is the "Combined System Risk Rating Guidance". The author did not find it on a public page. The mapping as a whole is NOT VERIFIED from that document.
- The LGD scale has six tiers (Call Report). The FCA FAQ uses the letters A to D. The letters of the other two tiers are NOT VERIFIED.
- The System statement defines the terms. Probability of default is "the probability that a borrower will experience a default within 12 months from the date of the determination of the risk rating. A default is considered to have occurred if the lender believes the borrower will not be able to pay its obligation in full or the borrower is past due more than 90 days." Institutions "review, at least on an annual basis, or when a credit action is taken, the probability of default category."

### What no regulation prescribes

- The use of a 14-point scale. FCA "has not adopted" it. But the Call Report asks for it, and the examiners check consistency with the System guidance. A scale of 1 to 5 cannot fill Schedule RC-F3. Inference of the author: the product should use the 14 points and derive the five UCS classes, with an override.
- The criteria that assign each PD point and each LGD tier. Institution choice, within the System guidance.
- The authority to assign or change a rating. Institution choice under 614.4150(e).

### Data an origination system needs

| Data item | Cite |
| --- | --- |
| PD rating, integer 1 to 14, per borrower | Call Report RC-F3; EM-22.2 |
| LGD rating, one of six tiers, per loan | Call Report RC-F3 |
| UCS class, one of five; split amounts when portions differ | Call Report RC-F2; 618.8430(c)(2) |
| Mapping from PD to UCS, with an override and a reason (for example a guarantee against loss) | EM-22.2; FCA FAQ 16 and 17 |
| Rating date, the person who assigned it, and the delegated authority | 614.4150(e); 618.8430 |
| Performance category (accrual, nonaccrual, 90 days past due still accruing) | 621.6; 621.10(a)(4) |

## 6. Allocation of stock cost and origination charges among loans closed together

### What a regulation requires

- The section number is correct: 12 CFR 617.7125(c). It reads: "A qualified lender must establish policies and procedures for EIR disclosures that clearly show the effect of the cost of borrower stock (or participation certificates) and loan origination charges on the interest rate of a loan. A qualified lender must also establish policies and procedures for determining major assumptions used in calculating the effective interest rate, e.g., criteria on how the cost of borrower stock (or participation certificates) and loan origination charges are assigned or allocated among multiple loans obtained by a borrower simultaneously."
- 617.7125(a): "A qualified lender must calculate the effective interest rate on a loan using the discounted cash flow method showing the effect of the time value of money."
- 617.7125(b): the cash flow stream "must include: (1) Principal and interest; (2) The cost of stock or participation certificates that a borrower is required to purchase in connection with the loan; and (3) Loan origination charges described in § 617.7115."
- 617.7110: "For subsequent loans to existing borrowers, only the cost of new stock or participation certificates, if any, purchased in connection with a new loan or advance of new funds must be included".
- 617.7115: "Any one-time charge paid by a borrower to a qualified lender in consideration for making a loan must be included in the effective interest rate as a loan origination charge."
- 617.7100(a): the disclosure applies to "all loans not subject to the Truth in Lending Act."

### What no regulation prescribes

- The allocation method. The rule requires "criteria". It does not say pro rata by loan amount, all to the first loan, or another method. Institution choice. The institution must write the method down and apply it the same way each time.

### Data an origination system needs

| Data item | Cite |
| --- | --- |
| Group of loans that one borrower closes at the same time | 617.7125(c) |
| Total new stock cost and total origination charges of the group | 617.7110; 617.7115 |
| Allocation method identifier (policy version) and the amount allocated to each loan | 617.7125(c) |
| Effective interest rate of each loan, by discounted cash flow | 617.7125(a), (b) |

## Section numbers that differ from the request

- 12 CFR 1003.4(a)(1)(i) is the ULI, which begins with the LEI. The LEI as an item of the submission is 12 CFR 1003.5(a)(3)(vii).
- 12 CFR 614.4150 does not mention guarantees or credit enhancements. It mentions "collateral" in paragraph (d) and delegations in paragraph (e).
- The UCS classes are not in 12 CFR part 621. They are in the Call Report instructions and the FCA examination guidance. The regulatory hook is 12 CFR 618.8430(c)(2).
- Bookletter BL-040 is about YBS lending. It does not classify commodities.
- The document of 2026-01-26 did not change the HVCRE definition in 628.2. It corrected Table A of Appendix A to part 628.
- 12 CFR 618.8430, 614.4362, 614.4165, 628.36 and 617.7125(c) match their topics.

## Test cases that follow from the text

1. **Spouse required as guarantor.** Input: an individual applies alone for an unsecured operating loan. The applicant meets the institution's standards alone. The system adds the spouse as a required guarantor. Expected: reject the requirement. Cite: 1002.7(d)(1); comment 7(d)(1)-1.
2. **Additional party necessary, spouse offered.** Input: the applicant does not meet the standards alone. The institution asks for a guarantor and names no person. The applicant offers the spouse. Expected: allow. A rule that says "the spouse must sign" fails. Cite: 1002.7(d)(5).
3. **Spouse signs the security instrument only.** Input: secured loan, and state law needs the spouse's signature to create a valid lien. Expected: the spouse has the role "security-only signer" on the mortgage. The spouse is not an obligor on the note, unless state law needs the note signature for the lien. Cite: 1002.7(d)(4); comment 7(d)(4)-1.
4. **Officers of a closely held company.** Input: a creditworthy farm corporation with two officers, one of them married. The institution requires guarantees from both officers and from the spouse of the married officer. Expected: the officer guarantees pass. The automatic spouse guarantee fails. Cite: comments 7(d)(6)-1 and 7(d)(6)-2.
5. **Guaranteed portion and the lending limit.** Input: lending limit base 100,000,000 USD, so the limit is 15,000,000 USD. Loans and commitments to the borrower total 16,000,000 USD. They include a 2,000,000 USD loan with a 90 percent FSA loan guarantee, documented in the file, with no evidence that it is unenforceable. Expected: 1,800,000 USD is excluded. The counted amount is 14,200,000 USD. The loan is within the limit. Without the documentation the counted amount is 16,000,000 USD and the loan fails. Cite: 614.4353; 614.4358(b)(1); 7 CFR 762.103(a).
6. **Attribution to a guarantor.** Input: borrower A guarantees 500,000 USD of a 2,000,000 USD loan to related borrower B. Expected: 500,000 USD counts toward the limit of A. If the file documents that the loan to B supports the credit decision "without considering the guarantee", 0 USD counts. Cite: 614.4359(a)(1)(i), (a)(1)(ii).
7. **Personal guarantee and capital.** Input: a 1,000,000 USD farm loan with a full written guarantee from the borrower's parent, a natural person. Expected: risk weight 100 percent on the whole amount. The guarantor is not an "eligible guarantor". Cite: 628.2; 628.36(b)(1); 628.32(f)(1).
8. **HVCRE reclassification with evidence.** Input: a 2,000,000 USD loan made on 2026-03-01 finances the construction of a commercial building for lease. Repayment depends on the future rent. No exclusion applies. Later the file holds evidence of substantial completion and a cash flow analysis that meets the institution's permanent financing criterion, and an authorized person approves. Expected: 150 percent before, then status "reclassified" and 100 percent. Cite: 628.2 HVCRE (1), (6); 628.32(j), (f)(1).
9. **HVCRE reclassification without evidence.** Input: the same loan. Construction is complete, but the cash flow does not meet the permanent financing criterion, or no analysis is on file. Expected: the status stays HVCRE at 150 percent. Both conditions of paragraph (6) are needed. Cite: 628.2 HVCRE (6)(i) and (6)(ii).
10. **HVCRE exclusions by amount, date and repayment source.** Inputs: (a) the same project with a loan of 450,000 USD; (b) the same project with a loan made on 2024-12-15; (c) a 900,000 USD loan to build a machine shed, repaid from ongoing farming operations. Expected: none is HVCRE. Case (c) fails criterion (1)(iii). Cite: 628.2 HVCRE (2)(v), (3); preamble at 89 FR 25123.
11. **Rating scale.** Inputs: PD 10; PD 12; PD 15; PD 11 on a loan with an FSA guarantee that is enforceable. Expected: Special Mention; Substandard; reject (the scale has 14 points); default class Substandard, with an allowed override to Acceptable and a recorded reason. Cite: FCA FAQ 24, 22, 16, 17; Call Report RC-F3; EM-22.2.
12. **Originator identifier and collection method.** Inputs: (a) a covered loan whose originator is registered: report the NMLSR ID. (b) a covered loan whose originator is not required to have an identifier and has none: report "NA". (c) the value "Exempt" for an ACA: reject. (d) an application taken in person, and the applicant declines to give ethnicity, race and sex: the system requires values by visual observation or surname and sets the flag. (e) the same by internet: "information not provided", no observation. Cite: 1003.4(a)(34); comment 4(a)(34)-2; 1003.3(d)(2); Appendix B to part 1003, paragraphs 10 and 11.
13. **Allocation of stock cost.** Input: a borrower closes two loans on the same day, with one stock purchase of 1,000 USD and one origination fee of 500 USD. Expected: the system applies the allocation method of the institution's policy and records the method. The amounts allocated to the two loans add up to 1,000 USD and 500 USD. A test must not assert a method as a legal requirement. Cite: 617.7125(c).
