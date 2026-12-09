# RESPA and Regulation X: origination duties for a Farm Credit lender

This note gives coding agents the rule text they need to bring the Real Estate Settlement Procedures Act (RESPA, 12 U.S.C. 2601 and following) and Regulation X (12 CFR part 1024) into the specification of a loan origination system. The lender is a fictional Agricultural Credit Association in Iowa. The note covers coverage, exemptions, each origination-stage duty, the Farm Credit exemptions, supervision, record retention and "business day". It does not cover loan servicing. It is not legal advice.

Date read: 2026-12-09

## Plain answer: is RESPA still current?

**Yes. RESPA and Regulation X are in force. No amendment, repeal or stay in 2024 to 2026 changes the origination duties.**

- **Statute.** The U.S. Code site showed the text "in effect through Public Law 119-154 (December 2, 2026)". The last amendment of the chapter is Pub. L. 116-342 (January 13, 2021). It added 12 U.S.C. 2603(d) (charitable zero-interest loans).
- **Regulation.** The eCFR showed Title 12 current through 2026-12-07. The last amendment of part 1024 took effect 2025-07-15 (90 FR 20791, interim final rule). It removed COVID-19 servicing rules from 1024.31, 1024.39 and 1024.41. It did not touch origination.
- **Origination sections.** The eCFR history starts 2017-01-01. It shows no later amendment of 1024.5, 1024.7, 1024.8, 1024.10, 1024.14, 1024.15, 1024.16, 1024.20 and 1024.33. Sections 1024.6 and 1024.17 last changed 2017-10-19. Section 1024.2 changed in 2023 (88 FR 16531, contact information, "non-substantive").
- **Pending, not law.** A proposed servicing rule (89 FR 60204, July 24, 2024) is not final. A request for information (91 FR 42382, July 9, 2026) asks about the integrated disclosures.
- **Courts.** I found no decision that vacates or stays an origination provision. The search was not exhaustive. Case law is NOT VERIFIED.

Three facts differ from older summaries:

1. The exemption for "a loan on property of 25 acres or more" is gone. 12 CFR 1024.5(b)(1) reads "[Reserved]". The 2015 annual edition had the exemption. The 2016 edition did not (amending rule: 78 FR 80104).
2. The servicing disclosure statement applies "only" to reverse mortgage transactions (12 CFR 1024.30(c)(1)).
3. For a closed-end consumer home loan, Regulation Z supplies the booklet, the estimate and the closing statement (12 CFR 1024.5(d)). Regulation X keeps four origination duties: the kickback rules, the affiliated business disclosure, the escrow rules and the counseling list.

## Sources

Quotes come from the eCFR point-in-time API (version 2026-12-07) and from uscode.house.gov. The CFPB interactive pages for 1024.5 and 1024.20 were a cross-check only. They matched. Cornell LII was not used.

| Section | URL read |
| --- | --- |
| 12 CFR part 1024 with appendix D and Supplement I | https://www.ecfr.gov/api/versioner/v1/full/2026-12-07/title-12.xml?part=1024 |
| Part 1024 amendment history | https://www.ecfr.gov/api/versioner/v1/versions/title-12.json?part=1024 |
| CFPB interactive Regulation X | https://www.consumerfinance.gov/rules-policy/regulations/1024/5/ (and `/20/`) |
| 12 CFR 1024.5, 2015 and 2016 editions | https://www.govinfo.gov/content/pkg/CFR-2015-title12-vol8/xml/CFR-2015-title12-vol8-sec1024-5.xml (and `CFR-2016`) |
| 12 CFR 617.7000; 12 CFR 1026.2, 1026.3, 1026.19, 1026.37, 1026.40 and comments 3(a), 29(a)-4 | eCFR API, same pattern (`part=617&section=617.7000`, `part=1026&section=...`) |
| 12 U.S.C. 2601 to 2617, 2241, 2261, 5514, 5517, 5581 | https://uscode.house.gov/us/usc/t12/s2602/ (same pattern for each section) |
| Federal Register search, part 1024 since 2024 | https://www.federalregister.gov/api/v1/documents.json |
| 90 FR 20791, 90 FR 20084, 91 FR 42382, 80 FR 22091 | https://www.federalregister.gov/documents/full_text/text/2025/05/16/2025-08643.txt (same pattern: 2025-08286, 2026-13834, 2015-09244) |
| FCA Examination Manual EM-33.1, published 2/2/2024 | https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/33.1.pdf |
| CFPB page on the booklet | https://www.consumerfinance.gov/learnmore/ |

## 1. Coverage

### 1.1 "Federally related mortgage loan" (12 CFR 1024.2(b))

RESPA and Regulation X "apply to federally related mortgage loans, except as provided in paragraphs (b) and (d)" (12 CFR 1024.5(a)). The definition has two parts. Both must be true.

- **Security.** "Any loan (other than temporary financing, such as a construction loan)" that "is secured by a first or subordinate lien on residential real property, including a refinancing". On the property there is, or the loan proceeds will build or place, "a structure or structures designed principally for occupancy of from one to four families" or "a manufactured home".
- **Lender.** One limb is enough. Limb (1)(ii)(A): the loan "Is made in whole or in part by any lender that is either regulated by or whose deposits or accounts are insured by any agency of the Federal Government".

**A Farm Credit System lender qualifies under limb (1)(ii)(A).** The Farm Credit Administration is "an independent agency in the executive branch of the Government" (12 U.S.C. 2241). FCA manual EM-33.1 says the definition covers a loan "made by a lender that is regulated by a federal agency (this includes all System institutions)".

Outside the definition: a loan with no lien on residential real property (unsecured, equipment, bare farmland); a building for five or more families; property not located in a State.

**Application** means "the submission of a borrower's financial information in anticipation of a credit decision relating to a federally related mortgage loan, which shall include the borrower's name, the borrower's monthly income, the borrower's social security number to obtain a credit report, the property address, an estimate of the value of the property, the mortgage loan amount sought, and any other information deemed necessary by the loan originator."

### 1.2 Full exemptions (12 CFR 1024.5(b))

An exempt loan is outside RESPA and all of Regulation X.

| Cite | Exemption | Decisive words |
| --- | --- | --- |
| (b)(1) | None. Was 25 acres. | "[Reserved]" |
| (b)(2); 12 U.S.C. 2606(a)(1) | Business purpose | "An extension of credit primarily for a business, commercial, or agricultural purpose, as defined by 12 CFR 1026.3(a)(1) of Regulation Z. Persons may rely on Regulation Z in determining whether the exemption applies." |
| (b)(3) | Temporary financing | "Temporary financing, such as a construction loan." Limits below. |
| (b)(4) | Vacant land | "Any loan secured by vacant or unimproved property, unless within two years from the date of the settlement of the loan, a structure or a manufactured home will be constructed or placed on the real property using the loan proceeds." |
| (b)(5) | Assumption | "Any assumption in which the lender does not have the right expressly to approve a subsequent person as the borrower". An assumption with permission "both required and obtained is covered". |
| (b)(6) | Conversion | "Any conversion ... to different terms that are consistent with provisions of the original mortgage instrument, as long as a new note is not required". |
| (b)(7) | Secondary market | "A bona fide transfer of a loan obligation in the secondary market is not covered", except for servicing (12 U.S.C. 2605, subpart C). |

Limits of the temporary financing exemption, 1024.5(b)(3):

- It "does not apply to a loan made to finance construction of 1- to 4-family residential property if the loan is used as, or may be converted to, permanent financing by the same lender or is used to finance transfer of title to the first user."
- "If a lender issues a commitment for permanent financing, with or without conditions, the loan is covered by this part."
- A construction loan, "other than a loan to a bona fide builder ..., is subject to this part if its term is for two years or more."
- "A 'bridge loan' or 'swing loan' in which a lender takes a security interest in otherwise covered 1- to 4-family residential property is not covered by RESPA and this part."

Purpose test, from the Regulation Z commentary to 1026.3(a):

- Comment 3(a)-1: "A creditor must determine in each case if the transaction is primarily for an exempt purpose."
- Comment 3(a)-3.ii.A: business-purpose credit includes "A loan to expand a business, even if it is secured by the borrower's residence or personal property."
- Comment 3(a)-8: an agricultural purpose includes planting, harvesting, storing, marketing and processing of crops and livestock "by a natural person engaged in farming". "The exemption also applies to a transaction involving real property that includes a dwelling (for example, the purchase of a farm with a homestead) if the transaction is primarily for agricultural purposes."

1024.5(b)(2) cites 1026.3(a)(1) (purpose) only. It does not cite 1026.3(a)(2) (credit to other than a natural person). Do not exempt a loan on borrower type alone (inference of the author).

### 1.3 Partial exemption for loans with the integrated disclosures (12 CFR 1024.5(d))

"Sections 1024.6, 1024.7, 1024.8, 1024.10, and 1024.33(a) do not apply to a federally related mortgage loan: (1) That is subject to the special disclosure requirements for certain consumer credit transactions secured by real property set forth in Regulation Z, 12 CFR 1026.19(e), (f), and (g); or (2) That satisfies the criteria in Regulation Z, 12 CFR 1026.3(h)."

- 12 CFR 1026.19(e)(1)(i) covers "a closed-end consumer credit transaction secured by real property or a cooperative unit, other than a reverse mortgage subject to § 1026.33".
- 12 CFR 1026.3(h) covers certain interest-free subordinate-lien housing assistance loans.
- Sections that do **not** apply to these loans: 1024.6 (booklet), 1024.7 (good faith estimate), 1024.8 (HUD-1), 1024.10 (HUD-1 inspection, delivery, retention), 1024.33(a) (servicing disclosure statement).
- All other sections apply. At origination: 1024.12, 1024.14, 1024.15, 1024.16, 1024.17, 1024.20.
- Regulation Z comment 29(a)-4.ii agrees: compliance with 1026.19(e) and (f) "satisfies the requirements of sections 4 and 5 of RESPA (other than the RESPA section 5(c) requirements regarding provision of a list of certified homeownership counselors)".

The two coverage tests differ. 12 CFR 1026.19(e)(1)(i) has no acreage, vacant land or temporary financing exemption. A consumer bridge loan can need a Loan Estimate and still be outside RESPA (inference of the author).

## 2. Origination duties

### 2.1 Duty table

"TRID loan" means a loan in 1024.5(d). "FRML" means a federally related mortgage loan that is not exempt under 1024.5(b).

| Duty and cite | Trigger | Due | Recipient | Content | Exemptions and limits |
| --- | --- | --- | --- | --- | --- |
| Special information booklet, "Your home loan toolkit" (1024.6) | Lender "receives, or ... prepares, a written application" | Deliver or mail "not later than three business days (as that term is defined in § 1024.2)" | One applicant | The Bureau's booklet, unchanged | Not for TRID loans; 12 CFR 1026.19(g) has the same duty. Not if denied within the 3 days. Not for refinancings, closed-end subordinate liens, reverse mortgages, or a loan "whose purpose is not the purchase of a 1- to 4-family residential property". A home-equity line uses the home-equity brochure (1024.6(a)(2)). |
| Good faith estimate (1024.7) and HUD-1 (1024.8, 1024.10) | Application; settlement | GFE "not later than 3 business days"; HUD-1 at or before settlement | Applicant; borrower and seller | Appendix C; appendix A | Not for TRID loans. A home-equity line: GFE met by 12 CFR 1026.40 disclosures (1024.7(h)); HUD-1 "exempted" (1024.8(a)). Only reverse mortgages remain (inference of the author; 91 FR 42382 describes the GFE for them). |
| No fee for disclosures (1024.12) | Any FRML | Always | n/a | No charge for preparing the HUD-1, "escrow account statements", or "statements required by the Truth in Lending Act" | Applies to TRID loans |
| No kickbacks or unearned fees (1024.14; 12 U.S.C. 2607) | Any settlement service for an FRML | Always | n/a | See 2.2 | Permitted payments: 1024.14(g)(1) |
| Affiliated business arrangement disclosure (1024.15(b)(1), appendix D) | Referral to an affiliated provider | "no later than the time of each referral or, if the lender requires use of a particular provider, the time of loan application" | "each person whose business is referred" | See 2.3 | A lender's referral: "at the time that the good faith estimate ... is provided" |
| Title company (1024.16; 12 U.S.C. 2608) | Sale of property bought with an FRML | Always | n/a | The seller must not require title insurance "from any particular title company" | A duty of the seller, not of the lender |
| Escrow limits and analysis (1024.17(c), (d)) | Lender establishes an escrow account | "Before establishing an escrow account" | n/a | See 2.5 | The section does not require an escrow account |
| Initial escrow account statement (1024.17(g)) | Escrow account established | "at settlement or within 45 calendar days of settlement for escrow accounts that are established as a condition of the loan"; otherwise "within 45 calendar days of the date of establishment" | Borrower | See 2.5 | Applies to TRID loans |
| List of homeownership counseling organizations (1024.20) | "a lender, mortgage broker, or dealer receives an application, or information sufficient to complete an application" | "not later than three business days" | "the loan applicant"; with several, "any loan applicant with primary liability" | See 2.4 | Applies to TRID loans. Exceptions in 2.4. |
| Servicing disclosure statement (1024.33(a)) | "a person applies for a reverse mortgage transaction" | "Within three days (excluding legal public holidays, Saturdays, and Sundays)" | Applicant | Whether servicing "may be assigned, sold, or transferred" | "only applies to reverse mortgage transactions" (1024.30(c)(1)). The Loan Estimate has its own "Servicing" line (12 CFR 1026.37(m)(6)). |

### 2.2 Kickbacks and unearned fees (12 CFR 1024.14)

- (b): "No person shall give and no person shall accept any fee, kickback or other thing of value pursuant to any agreement or understanding, oral or otherwise, that business incident to or part of a settlement service involving a federally related mortgage loan shall be referred to any person."
- (c): no split of a charge "other than for services actually performed". A charge "for which no or nominal services are performed or for which duplicative fees are charged is an unearned fee".
- (d): "thing of value" includes money, discounts, commissions, dividends, special banking terms and trips.
- (e): an agreement "may be established by a practice, pattern or course of conduct."
- (g)(1) permits, among others: payment by a lender "to its duly appointed agent or contractor for services actually performed in the origination, processing, or funding of a loan"; "a bona fide salary or compensation or other payment for goods or facilities actually furnished or for services actually performed"; "An employer's payment to its own employees for any referral activities."
- Penalties, 12 U.S.C. 2607(d): fine up to $10,000 or prison up to one year; civil liability of "three times the amount of any charge paid".

What an origination system can record or check (inferences of the author):

- Each settlement service provider on the loan, with the service and the charge.
- Who referred or required each provider.
- Each loan-related payment the lender makes or receives, with payee, amount and service performed.
- A flag for an affiliated provider. The flag opens the disclosure task in 2.3.
- A block on a fee line with no named service, on a duplicate fee, and on a fee for preparing disclosures (1024.12).

### 2.3 Affiliated business arrangement (12 CFR 1024.15)

- Definition, 12 U.S.C. 2602(7): the referring person (or an associate) "has either an affiliate relationship with or a direct or beneficial ownership interest of more than 1 percent in a provider of settlement services" and refers business to it.
- Condition 1: "a written disclosure, in the format of the Affiliated Business Arrangement Disclosure Statement set forth in appendix D", of "the nature of the relationship (explaining the ownership and financial interest)" and "an estimated charge or range of charges". It must be "on a separate piece of paper".
- Condition 2: no required use. A lender may still require "an attorney, credit reporting agency, or real estate appraiser chosen by the lender to represent the lender's interest".
- Condition 3: the only thing of value received, other than 1024.14(g) payments, "is a return on an ownership interest or franchise relationship."
- Appendix D fields: To, From, Property, Date; the relationship and percentage of ownership; provider, service and charge or range; "You are NOT required to use the listed provider(s)"; acknowledgment and signature.
- For a TRID loan, give the disclosure no later than the referral and no later than the Loan Estimate (inference of the author; the rule text still names the good faith estimate).

### 2.4 Counseling list (12 CFR 1024.20)

- Content: "a clear and conspicuous written list of homeownership counseling organizations that provide relevant counseling services in the loan applicant's location."
- Source: the list "shall be obtained no earlier than 30 days prior to the time when the list is provided" from "The Web site maintained by the Bureau" or from "Data made available by the Bureau or HUD ..., provided that the data is used in accordance with instructions provided with the data."
- Delivery: in person, by mail or by other means. Electronic form needs E-Sign consent. The list may be combined with other mortgage disclosures.
- A broker or dealer may give the list. "The lender is responsible for ensuring that the list ... is provided".
- Exceptions: the lender "denies the application or the loan applicant withdraws the application" within the three business days ((a)(5)); a reverse mortgage subject to 12 CFR 1026.33(a) ((c)(1)); a timeshare loan ((c)(2)).
- A home-equity line may use the timing of 12 CFR 1026.40(b) instead ((b)).
- The duty has no purchase-only limit. It covers refinancings and subordinate liens.
- Supplement I has no comment on 1024.20. The interpretive rule 80 FR 22091 (April 21, 2015) gives the data instructions. A list of ten HUD-approved housing counseling agencies complies. They are the ten closest to the centroid of the five-digit zip code of the applicant's current address. The mailing address, or the property zip code when the applicant has none, is also allowed.
- Fields per agency, when the HUD data has them: name, phone number, street address, city, state, zip code, website URL, email address, counseling services provided, languages spoken. Translate codes into words.
- Required accompanying text (80 FR 22093): "The counseling agencies on this list are approved by the U.S. Department of Housing and Urban Development (HUD), and they can offer independent advice about whether a particular set of mortgage loan terms is a good fit based on your objectives and circumstances, often at little or no cost to you. This list shows you several approved agencies in your area. You can find other approved counseling agencies at the Consumer Financial Protection Bureau's (CFPB) Web site: consumerfinance.gov/mortgagehelp or by calling 1-855-411-CFPB (2372). You can also access a list of nationwide HUD-approved counseling intermediaries at http://portal.hud.gov/hudportal/HUD?src=/ohc_nint."

### 2.5 Escrow accounts (12 CFR 1024.17)

- "Servicer" here includes the lender: "A lender or servicer (hereafter servicer)" ((c)(1)).
- Deposit at creation ((c)(1)(i)): enough to pay charges "attributable to the period from the date such payment(s) were last paid until the initial payment date", computed "so that the lowest month end target balance projected for the escrow account computation year is zero". Plus "a cushion that shall be no greater than one-sixth (1/6) of the estimated total annual payments from the escrow account."
- Monthly amount ((c)(1)(ii)): "one-twelfth (1/12) of the total annual escrow payments which the servicer reasonably anticipates paying from the account", plus the cushion.
- "Before establishing an escrow account, the servicer must conduct an escrow account analysis" ((c)(2)). "All servicers must use the aggregate accounting method" ((c)(4)). "A servicer must not practice pre-accrual" ((c)(6)).
- Estimates ((c)(7)): the known charge; if unknown, the preceding year's charge, with at most the latest yearly CPI change.
- Disbursement dates: "on or before the deadline to avoid a penalty" ((k)(1)).
- A lower cushion limit in the loan documents or in State law controls ((c)(8), (d)(2)(i)(C)).
- Initial statement content ((g)(1)(i)): the "monthly mortgage payment and the portion of the monthly payment going into the escrow account"; itemized "estimated taxes, insurance premiums, and other charges" with "the anticipated disbursement dates"; "the amount that the servicer selects as a cushion"; "a trial running balance".

## 3. Exemptions for Farm Credit lenders

12 CFR 1024.30(b): "Except as otherwise provided in § 1024.41(j), §§ 1024.38 through 1024.41 of this subpart shall not apply to the following: (1) A servicer that qualifies as a small servicer pursuant to 12 CFR 1026.41(e)(4); (2) A servicer with respect to any reverse mortgage transaction ...; and (3) A servicer with respect to any mortgage loan for which the servicer is a qualified lender as that term is defined in 12 CFR 617.7000."

- The exempted sections are servicing rules: 1024.38 (servicing policies), 1024.39 (early intervention), 1024.40 (continuity of contact), 1024.41 (loss mitigation).
- **The exemption removes no origination duty.** FCA EM-33.1: "Qualified lenders and small servicers remain subject to all other requirements of the RESPA and Regulation X, unless another exemption applies."
- 12 CFR 617.7000: "Qualified lender means: (1) A System institution, except a bank for cooperatives, that makes loans as defined in this section". "Loan means an extension of credit made to a farmer, rancher, or producer or harvester of aquatic products, for any agricultural or aquatic purpose and other credit needs of the borrower".
- Comment 30(b)-1, "Exemption for Farm Credit System institutions", limits the exemption for other financing institutions to loans discounted or pledged under 12 U.S.C. 2015(b)(1).
- Part 1024 names the Farm Credit System nowhere else. 12 U.S.C. 2601 to 2617 do not contain the words "Farm Credit" (text search).

## 4. Supervision and enforcement

- **Rule writer:** the CFPB (12 U.S.C. 2617(a); 12 U.S.C. 5581(b)(7)).
- **Examiner:** the FCA. EM-33.1, procedure 4: "Evaluate the adequacy of guidance and controls to ensure compliance with the Real Estate Settlement Procedures Act (RESPA) and Regulation X."
- **CFPB powers excluded:** "The Bureau shall have no authority to exercise any power to enforce this title with respect to a person regulated by the Farm Credit Administration." That person is "any Farm Credit System institution that is chartered and subject to the provisions of the Farm Credit Act of 1971" (12 U.S.C. 5517(k)).
- **FCA powers:** a notice of charges and a cease and desist order when an institution "is violating or has violated ... a law, rule, or regulation" (12 U.S.C. 2261).
- **Kickbacks:** "The Bureau, the Secretary, or the attorney general or the insurance commissioner of any State may bring an action to enjoin violations of this section" (12 U.S.C. 2607(d)(4)). Private parties can sue.
- **Time limits:** 1 year for private actions under 2607 or 2608; 3 years for government actions (12 U.S.C. 2614).
- NOT VERIFIED: whether the Bureau can use 12 U.S.C. 2607(d)(4) against a System institution. Section 5517(k) speaks of "this title" (the Consumer Financial Protection Act).

## 5. Record retention

Subparts A and B have no general retention rule. The text has only these periods.

| Cite | Record | Period | For this lender |
| --- | --- | --- | --- |
| 1024.14(h) | "Any documents provided pursuant to this section" | "five (5) years from the date of execution" | Yes |
| 1024.15(d) | The affiliated business disclosure | "5 years after the date of execution" | Yes |
| 1024.7(f) | Reason for a revised GFE | "no less than 3 years after settlement" | GFE loans only |
| 1024.10(e) | "each completed HUD-1 or HUD-1A and related documents" | "five years after settlement" | HUD-1 loans only |

- No period is stated for the counseling list, the booklet or the initial escrow account statement.
- Keep the list, its source date, the delivery date and the delivery method in the loan file (inference of the author).
- Records for the Loan Estimate and Closing Disclosure fall under 12 CFR 1026.25: NOT VERIFIED here.

## 6. "Business day" and time counting

| Duty | Counting rule | Cite |
| --- | --- | --- |
| Booklet, GFE, counseling list | "Business day means a day on which the offices of the business entity are open to the public for carrying on substantially all of the entity's business functions." | 1024.2(b) |
| Servicing disclosure statement | "three days (excluding legal public holidays, Saturdays, and Sundays)" | 1024.33(a) |
| Initial escrow account statement | "45 calendar days" | 1024.17(g) |
| Loan Estimate delivery, Regulation Z booklet | The same general definition, for "the creditor's offices". A second definition (all calendar days except Sundays and legal public holidays) serves other Regulation Z deadlines. | 12 CFR 1026.2(a)(6) |

- The Regulation X business day follows the lender's own open days. The system needs a lender calendar (inference of the author).
- A Saturday counts only if the lender is open for substantially all business functions.
- A duty to mail is met "by placing the document in the mail (whether or not received by the addressee)" (1024.11).

## 7. What follows for an origination system

Decision table for the applicability rule. Evaluate the rows in order. The first match decides.

Duty codes: **S8** = 1024.14 and 1024.15. **FEE** = 1024.12. **ESC** = 1024.17, when an escrow account is established. **HCL** = counseling list. **BKL** = booklet. **GFE**, **HUD**, **SDS** = good faith estimate, HUD-1, servicing disclosure statement.

| # | Lien on residential real property, 1 to 4 families | Acreage | Primary purpose | Temporary financing | Integrated disclosures | Regulation X duties | Cite |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | No | any | any | any | any | None | 1024.2(b) |
| 2 | Yes | any | Business, commercial or agricultural | any | No | None | 1024.5(b)(2) |
| 3 | Yes | any | Consumer | Bridge or swing loan | not used | None | 1024.5(b)(3) |
| 4 | Yes, to be built | any | Consumer | Construction-only, under 2 years, not convertible, no permanent commitment | not used | None | 1024.5(b)(3) |
| 5 | Land only, no structure from the proceeds within 2 years | any | Consumer | any | not used | None | 1024.5(b)(4) |
| 6 | Yes | any | Consumer | No | Yes (closed-end, not reverse), or 1026.3(h) | S8, FEE, ESC, HCL. Not BKL, GFE, HUD, SDS. | 1024.5(d) |
| 7 | Yes | any | Consumer | No | No: home-equity line | S8, FEE, ESC, HCL. BKL by brochure. GFE by 1026.40 disclosures. No HUD, no SDS. | 1024.6(a)(2); 1024.7(h); 1024.8(a) |
| 8 | Yes | any | Consumer | No | No: reverse mortgage | S8, FEE, GFE, HUD, SDS. No BKL. No HCL if subject to 1026.33(a). | 1024.6(a)(3); 1024.20(c)(1); 1024.33(a) |

- **Acreage is no longer an input.** Keep the column only to prove it in tests.
- "None" in rows 3 to 5 is for Regulation X only. Regulation Z can still require a Loan Estimate (inference of the author).
- Row 6 is the normal covered case for this lender: a rural home loan or a home refinance.
- A construction-permanent loan, a construction loan of two years or more to a non-builder, and a loan with a permanent commitment are not temporary financing (1024.5(b)(3)).
- The counseling list clock starts at "an application, or information sufficient to complete an application". Record that timestamp. Stop the task on denial or withdrawal within the period, and record the reason.

## 8. Test cases that follow from the text

Assume an Iowa property, a natural person as borrower, and a lender open Monday to Friday.

| # | Inputs | Expected result | Cite |
| --- | --- | --- | --- |
| 1 | Purchase of a house on 10 acres. Personal use. Closed-end first lien. | Covered, row 6. Counseling list, section 8 rules and escrow rules apply. Booklet and estimates come from Regulation Z. | 1024.2(b); 1024.5(d)(1) |
| 2 | Same loan, house on 30 acres. | Same result as case 1. | 1024.5(b)(1) "[Reserved]" |
| 3 | Farm operating loan secured by the farmhouse. | Exempt. No Regulation X duty. | 1024.5(b)(2); comment 3(a)-3.ii.A |
| 4 | Purchase of a 160-acre farm with a homestead. Primary purpose is farming. | Exempt. | 1024.5(b)(2); comment 3(a)-8 |
| 5 | Bridge loan, 6 months, secured by the borrower's present home. Personal use. | Exempt. | 1024.5(b)(3), last sentence |
| 6 | Construction-only loan to a consumer, 12 months, no permanent commitment, cannot convert. | Exempt. | 1024.5(b)(3) |
| 7 | Same as case 6 with a 24-month term, or with conversion to permanent financing by the same lender. | Covered, row 6. | 1024.5(b)(3) |
| 8 | Loan on a vacant lot, personal use, no building from the proceeds. | Exempt. If the proceeds place a manufactured home within 2 years: covered. | 1024.5(b)(4) |
| 9 | Case 1 application received Monday 2026-03-02. | List due no later than Thursday 2026-03-05. Denial on Wednesday 2026-03-04: no list required. | 1024.20(a)(1), (a)(5) |
| 10 | Case 1 application received Friday 2026-03-06. | List due no later than Wednesday 2026-03-11. | 1024.20(a)(1); 1024.2(b) |
| 11 | Escrow account as a loan condition. Yearly disbursements: taxes $2,400, insurance $1,200. Settlement 2026-04-15. | Maximum cushion $600. Monthly escrow payment $300 before any cushion share. Initial statement at settlement or no later than 2026-05-30. | 1024.17(c)(1), (g)(1) |
| 12 | Lender refers the borrower to a title agency in which the lender owns 25 percent. | Appendix D disclosure on a separate paper, no later than the referral. No required use. Keep it 5 years. | 12 U.S.C. 2602(7); 1024.15(b), (d) |

Case 11 counts the day after settlement as day 1 (inference of the author).

## 9. Not verified

- Case law from 2024 to 2026. News reports mention litigation about the Bureau's funding. No official source was read.
- The Bureau's power under 12 U.S.C. 2607(d)(4) against a System institution.
- "Qualified lender" status for a rural home loan to a non-farmer. This is a servicing question.
- The actual effective date of the rule that removed the 25-acre exemption. The 2015 edition stated "effective Aug. 1, 2015".
- 12 CFR 1026.25, 1026.38 and the content rules of 1026.37. See the TRID note.
- Appendices A, B, C and E of part 1024, the escrow statement formats, and parts II.E and III of 80 FR 22091. Not read. Web addresses in 80 FR 22091 were not tested.
- Iowa law on escrow accounts and settlements. Not researched.
- Whether a version of FCA EM-33.1 newer than 2/2/2024 exists.
- 12 U.S.C. 2605(a) still requires a servicing disclosure "at the time of application". How it is met for a home-equity line was not checked.
