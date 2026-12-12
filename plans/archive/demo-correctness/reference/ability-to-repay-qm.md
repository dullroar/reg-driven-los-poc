# Ability to repay and qualified mortgages: 12 CFR 1026.43 and related rules

This note gives the rule text for the ability-to-repay determination and for the small creditor portfolio qualified mortgage test. The readers are coding agents with no web access. The note covers 12 CFR 1026.43, points and fees (1026.32(b)(1)), the small creditor test (1026.35(b)(2)(iii)), record retention (1026.25(c)(3)) and the HMDA debt-to-income data point (1003.4(a)(23)). It is a reading of the official text. It is not legal advice. No lawyer reviewed it.

Date read: 2026-12-09

## Sources

| Section | URL | How it was read |
| --- | --- | --- |
| 12 CFR 1026.43, 1026.32, 1026.35, 1026.25, 1026.2, 1026.3, 1026.4, 1026.18 | `https://www.ecfr.gov/current/title-12/section-1026.43` (same pattern for each section) | eCFR versioner API, text as of 2026-12-03 |
| Supplement I to Part 1026 (official interpretations) | `https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-43/`, `/interp-35/`, `/interp-32/`, `/interp-25/` | CFPB pages. Dollar figures and the (e)(5) comments were also checked in eCFR Supplement I |
| 12 CFR 1003.4, 1003.3 and Supplement I to Part 1003 | `https://www.ecfr.gov/current/title-12/section-1003.4` | eCFR versioner API, text as of 2026-12-03 |
| 2026 threshold adjustments, 90 FR 57890 (2025-12-15) | `https://www.federalregister.gov/d/2025-22773` | Full text |
| 2027 threshold adjustments, FR Doc. 2026-25165 | `https://www.federalregister.gov/public-inspection/2026-25165/truth-in-lending-regulation-z-annual-threshold-adjustments-credit-cards-hoepa-and-qualified` | Public inspection text, filed 2026-12-09 |
| 2026 asset-size threshold, 91 FR 447 (2026-01-07) | `https://www.federalregister.gov/d/2026-00085` | Full text |
| PACE final rule, 90 FR 2434 (2025-01-10) | `https://www.federalregister.gov/d/2024-30628` | Abstract and dates only |
| Statement on Ability To Repay and Immigration Status, 91 FR 34607 (2026-06-08) | `https://www.federalregister.gov/d/2026-11447` | Full text |

No official host refused automated reading. This note does not use law.cornell.edu.

Each statement comes from text that was read on the date above, unless the words NOT VERIFIED are next to it. "Comment 43(e)(5)-3" refers to the official interpretation in Supplement I. Quoted rule text is in quotation marks or in a quote block.

## 1. Scope: 1026.43(a)

The section applies to:

> any consumer credit transaction that is secured by a dwelling, as defined in § 1026.2(a)(19), including any real property attached to a dwelling

| Excluded transaction | Cite | Excluded from |
| --- | --- | --- |
| Home equity line of credit subject to 1026.40 | (a)(1) | All of 1026.43 |
| Loan secured by an interest in a timeshare plan | (a)(2) | All of 1026.43 |
| Reverse mortgage subject to 1026.33 | (a)(3)(i) | Paragraphs (c) through (f) |
| Temporary or "bridge" loan with a term of 12 months or less, including "a loan to finance the initial construction of a dwelling" | (a)(3)(ii) | Paragraphs (c) through (f) |
| "A construction phase of 12 months or less of a construction-to-permanent loan" | (a)(3)(iii) | Paragraphs (c) through (f) |
| Housing Finance Agency programs, certain nonprofit and community creditors, certain Emergency Economic Stabilization Act programs | (a)(3)(iv) to (vi) | Paragraphs (c) through (f) |

Points that decide tests:

- Consumer credit is credit "primarily for personal, family, or household purposes" (1026.2(a)(12)). Section 1026.43 "does not apply to an extension of credit primarily for a business, commercial, or agricultural purpose, even if it is secured by a dwelling" (comment 43(a)-1; exemption in 1026.3(a)). This is important for a Farm Credit lender.
- A dwelling is "a residential structure that contains one to four units" (1026.2(a)(19)). The text does not limit the section to a principal dwelling.
- A renewal of one year or less does not add to the term of a bridge loan or a construction phase (comments 43(a)(3)-1, -2).
- The permanent phase "is not exempt". It "may be a qualified mortgage if it satisfies the appropriate requirements" (comment 43(a)(3)-2).

## 2. Definitions: 1026.43(b)

| Term | Cite | Definition |
| --- | --- | --- |
| Covered transaction | (b)(1) | A consumer credit transaction secured by a dwelling, other than a transaction exempt under (a) |
| Fully indexed rate | (b)(3) | "the interest rate calculated using the index or formula that will apply after recast, as determined at the time of consummation, and the maximum margin that can apply at any time during the loan term" |
| Higher-priced covered transaction | (b)(4) | See the threshold table below |
| Loan amount | (b)(5) | "the principal amount the consumer will borrow as reflected in the promissory note or loan contract" |
| Mortgage-related obligations | (b)(8) | "property taxes; premiums and similar charges identified in § 1026.4(b)(5), (7), (8), and (10) that are required by the creditor; fees and special assessments imposed by a condominium, cooperative, or homeowners association; ground rent; and leasehold payments" |
| Simultaneous loan | (b)(12) | "another covered transaction or home equity line of credit subject to § 1026.40 that will be secured by the same dwelling and made to the same consumer at or before consummation of the covered transaction or, if to be made after consummation, will cover closing costs of the first covered transaction" |
| Third-party record | (b)(13) | (i) A record "prepared or reviewed by an appropriate person other than the consumer, the creditor, or the mortgage broker" or their agent. (ii) A copy of a tax return filed with the IRS or a State. (iii) "A record the creditor maintains for an account of the consumer held by the creditor". (iv) The creditor's employment record, if the consumer is its employee |

The 1026.4(b) charges are these four:

- (5) Insurance or guarantee that protects the creditor against default.
- (7) Credit life, accident, health or loss-of-income insurance.
- (8) Property and liability insurance.
- (10) Debt cancellation or suspension coverage.

Insurance that the creditor does not require is not a mortgage-related obligation (comment 43(b)(8)-3).

Fully indexed rate: ignore a discounted or premium initial rate, and ignore periodic rate caps. The creditor may use the lifetime maximum rate. For a fixed-rate or step-rate loan, use the maximum rate that can apply during the loan term (comments 43(b)(3)-1, -3, -4, -5).

### Higher-priced covered transaction thresholds: (b)(4)

The test compares the annual percentage rate (APR) with the average prime offer rate (APOR) "for a comparable transaction as of the date the interest rate is set". The transaction is higher-priced when the APR exceeds the APOR by the amount below "or more".

| Transaction | APR minus APOR |
| --- | --- |
| First lien, not a qualified mortgage under (e)(5), (e)(6) or (f) | 1.5 percentage points or more |
| First lien, qualified mortgage under (e)(5), (e)(6) or (f) | 3.5 percentage points or more |
| Subordinate lien | 3.5 percentage points or more |

Use the last date on which the rate is set before consummation (comment 43(b)(4)-3).

## 3. General ability-to-repay rule: 1026.43(c)

Paragraph (c)(1):

> A creditor shall not make a loan that is a covered transaction unless the creditor makes a reasonable and good faith determination at or before consummation that the consumer will have a reasonable ability to repay the loan according to its terms.

The rule gives no underwriting standard. The rule and the commentary "do not specify how much income is needed to support a particular level of debt" (comment 43(c)(1)-1.i).

### The eight factors: (c)(2)

| No. | Cite | Factor that the creditor "must consider" |
| --- | --- | --- |
| 1 | (c)(2)(i) | Current or reasonably expected income or assets, other than the value of the dwelling (and attached real property) that secures the loan |
| 2 | (c)(2)(ii) | Current employment status, if the creditor relies on employment income |
| 3 | (c)(2)(iii) | Monthly payment on the covered transaction, calculated under (c)(5) |
| 4 | (c)(2)(iv) | Monthly payment on a simultaneous loan that the creditor "knows or has reason to know will be made", calculated under (c)(6) |
| 5 | (c)(2)(v) | Monthly payment for mortgage-related obligations |
| 6 | (c)(2)(vi) | Current debt obligations, alimony and child support |
| 7 | (c)(2)(vii) | Monthly debt-to-income ratio or residual income, under (c)(7) |
| 8 | (c)(2)(viii) | Credit history |

Points from the official interpretation:

- A creditor needs to consider and verify only the income or assets on which it relies (comments 43(c)(2)(i)-2, 43(c)(4)-1).
- Seasonal income from "the sale of crops or from agricultural employment": the creditor may divide the annual income "equally across 12 months" (comment 43(c)(2)(i)-4).
- If the application or the records show a future change, such as a planned retirement, "the creditor must consider that information" (comment 43(c)(1)-2).
- For joint obligors, include the debts and the credit history of all joint applicants. Do not include a surety or guarantor (comments 43(c)(2)(vi)-2, 43(c)(2)(viii)-2).
- Mortgage-related obligations count with or without an escrow account. Only recurring payments count (comment 43(c)(2)(v)-1).
- A non-monthly obligation can be divided into monthly, pro rata amounts. The creditor "need not project potential changes" in taxes and insurance (comments 43(c)(2)(v)-4, -5).
- The rule sets no minimum credit score (comment 43(c)(2)(viii)-1).

### Verification: (c)(3) and (c)(4)

Paragraph (c)(3):

> A creditor must verify the information that the creditor relies on in determining a consumer's repayment ability under § 1026.43(c)(2) using reasonably reliable third-party records

| Exception | Cite | Rule |
| --- | --- | --- |
| Income or assets | (c)(3)(i) | Verify under (c)(4) |
| Employment status | (c)(3)(ii) | Oral verification is permitted "if the creditor prepares a record of the information obtained orally" |
| Debt that the application states but the credit report does not show | (c)(3)(iii) | "the creditor need not independently verify such an obligation" |

Paragraph (c)(4) requires "third-party records that provide reasonably reliable evidence of the consumer's income or assets". The creditor may use an IRS tax-return transcript. The other example records in (c)(4)(i) to (viii) are:

- Copies of filed Federal or State tax returns.
- IRS Form W-2s or similar IRS forms.
- Payroll statements, including military Leave and Earnings Statements.
- Financial institution records.
- Records from the employer, or from a third party that got the information from the employer.
- Government agency records of income from benefits or entitlements.
- Receipts from check cashing services or from a funds transfer service.

Points from the official interpretation:

- Records must be "specific to the individual consumer". Averages for an area or an employer do not verify income (comment 43(c)(3)-1).
- The consumer can supply the third-party records (comment 43(c)(3)-2).
- A credit report verifies the items that are usually on it. It does not verify an item that it does not list, for example alimony (comment 43(c)(3)-3).
- A property tax record is reliable if a governmental organization supplied the information (comment 43(c)(3)-5).
- An unidentified deposit is not verified income (comment 43(c)(4)-4).

### Payment calculation: (c)(5)

The general rule in (c)(5)(i) uses:

> (A) The fully indexed rate or any introductory interest rate, whichever is greater; and
> (B) Monthly, fully amortizing payments that are substantially equal.

Convert quarterly or other scheduled payments to monthly payments for this calculation (comment 43(c)(5)(i)-3). Payments are substantially equal when, for example, "no two monthly payments vary from each other by more than 1 percent" (comment 43(c)(5)(i)-4).

| Loan type | Cite | Payment to use |
| --- | --- | --- |
| Balloon payment, not a higher-priced covered transaction | (c)(5)(ii)(A)(1) | "The maximum payment scheduled during the first five years after the date on which the first regular periodic payment will be due" |
| Balloon payment, higher-priced covered transaction | (c)(5)(ii)(A)(2) | "The maximum payment in the payment schedule, including any balloon payment" |
| Interest-only loan | (c)(5)(ii)(B) | The greater of the fully indexed rate or the introductory rate. Substantially equal monthly payments that repay the loan amount over the term that remains at recast |
| Negative amortization loan | (c)(5)(ii)(C) | The same rate. Substantially equal monthly payments that repay the maximum loan amount over the term that remains at recast |

A balloon payment is "a payment that is more than two times a regular periodic payment" (1026.18(s)(5)(i)).

### Simultaneous loans: (c)(6)

Include the payment on a simultaneous loan, with its mortgage-related obligations. For a covered transaction, calculate the payment under (c)(5). For a home equity line of credit, use:

> the periodic payment required under the terms of the plan and the amount of credit to be drawn at or before consummation of the covered transaction

### Debt-to-income ratio or residual income: (c)(7)

| Term | Cite | Definition |
| --- | --- | --- |
| Total monthly debt obligations | (c)(7)(i)(A) | The sum of: the payment on the covered transaction under (c)(5); simultaneous loans under (c)(6); mortgage-related obligations; and current debt obligations, alimony and child support |
| Total monthly income | (c)(7)(i)(B) | "the sum of the consumer's current or reasonably expected income, including any income from assets" |
| Monthly debt-to-income ratio | (c)(7)(ii)(A) | "the ratio of the consumer's total monthly debt obligations to the consumer's total monthly income" |
| Monthly residual income | (c)(7)(ii)(B) | "the consumer's remaining income after subtracting the consumer's total monthly debt obligations from the consumer's total monthly income" |

The creditor considers one of the two. The rule sets no limit (comment 43(c)(7)-1):

> Section 1026.43(c) does not prescribe a specific monthly debt-to-income ratio with which creditors must comply.

The creditor sets its own threshold. It may use residual income as a second check, and it may use compensating factors such as other assets (comments 43(c)(7)-2, -3).

## 4. Safe harbor and rebuttable presumption: 1026.43(e)(1)

| Result | Cite | Condition |
| --- | --- | --- |
| Safe harbor: the creditor or assignee "complies with the repayment ability requirements of paragraph (c)" | (e)(1)(i)(A) | A qualified mortgage under (e)(2), (4), (5), (6) or (f) "that is not a higher-priced covered transaction" |
| Safe harbor | (e)(1)(i)(B) | A seasoned qualified mortgage under (e)(7), "regardless of whether the loan is a higher-priced covered transaction" |
| Rebuttable presumption: the creditor or assignee "is presumed to comply" | (e)(1)(ii)(A) | A qualified mortgage under (e)(2), (4), (5), (6) or (f) "that is a higher-priced covered transaction" |

The thresholds are in (b)(4), in section 2. For a first-lien qualified mortgage under (e)(5), the threshold is 3.5 percentage points, not 1.5.

Paragraph (e)(1)(ii)(B) says how a person rebuts the presumption. The person must prove that the creditor "did not make a reasonable and good faith determination of the consumer's repayment ability at the time of consummation". The proof must show that the consumer's income, debts and loan payments left "insufficient residual income or assets" to pay living expenses.

The rule does not prohibit a loan that is not a qualified mortgage. That loan must agree with the general rule in (c), and it has no presumption.

## 5. General qualified mortgage: 1026.43(e)(2)

This is the current text. The 2021 General QM Amendments (85 FR 86308) removed the 43 percent debt-to-income limit and added the price-based test. They apply to all applications received on or after 2022-10-01 (comment 43-2).

| Requirement | Cite | Text |
| --- | --- | --- |
| Product restrictions | (e)(2)(i) | "regular periodic payments that are substantially equal, except for the effect that any interest rate change after consummation has on the payment in the case of an adjustable-rate or step-rate mortgage". The payments must not: (A) "Result in an increase of the principal balance"; (B) "Allow the consumer to defer repayment of principal"; (C) "Result in a balloon payment" |
| Term limit | (e)(2)(ii) | "the loan term does not exceed 30 years" |
| Points and fees | (e)(2)(iii) | Total points and fees "do not exceed the amounts specified in paragraph (e)(3)" |
| Underwriting payment | (e)(2)(iv) | The creditor underwrites, "taking into account the monthly payment for mortgage-related obligations", with (A) "The maximum interest rate that may apply during the first five years after the date on which the first regular periodic payment will be due" and (B) payments of principal and interest that repay either (1) the outstanding principal balance over the remaining term as of the date the rate adjusts to that maximum, or (2) "The loan amount over the loan term" |
| Consider and verify | (e)(2)(v) | At or before consummation the creditor (A) considers income or assets, debt obligations, alimony, child support, and monthly debt-to-income ratio or residual income, and (B) verifies income or assets under (c)(4) and debts, alimony and child support under (c)(3) |
| Price-based test | (e)(2)(vi) | The APR "does not exceed the average prime offer rate for a comparable transaction as of the date the interest rate is set by the amounts" below |

Points from the official interpretation (they apply to (e)(5) also, but not the last point):

- Payments can be "on a monthly or other periodic basis". A "single-payment transaction may not be a qualified mortgage" (comment 43(e)(2)(i)-1).
- A loan defers principal "if one or more of the periodic payments may be applied solely to accrued interest". Graduated payment mortgages "may not be qualified mortgages" (comment 43(e)(2)(i)-2).
- For a fixed-rate loan, the (e)(2)(iv) rate is the rate at consummation. For an adjustable-rate loan, assume that the rate increases as fast as the caps permit (comments 43(e)(2)(iv)-2, -3).
- To "consider", a creditor "must maintain written policies and procedures". It must keep documents that show how it used the factors, for example an underwriter worksheet (comment 43(e)(2)(v)(A)-1). The comment is for (e)(2)(v), which (e)(5) does not use. It is a good model for (e)(5) evidence.

Price-based thresholds, from (e)(2)(vi) and comment 43(e)(2)(vi)-3. A loan fails when APR minus APOR is equal to or more than the spread.

| Transaction | Spread | 2026 loan amount | 2027 loan amount |
| --- | --- | --- | --- |
| First lien | 2.25 | >= $137,958 | >= $143,215 |
| First lien | 3.5 | >= $82,775 and < $137,958 | >= $85,929 and < $143,215 |
| First lien | 6.5 | < $82,775 | < $85,929 |
| First lien, manufactured home | 6.5 | < $137,958 | < $143,215 |
| Subordinate lien | 3.5 | >= $82,775 | >= $85,929 |
| Subordinate lien | 6.5 | < $82,775 | < $85,929 |

A qualified mortgage under (e)(5) does not use this test.

## 6. Points and fees: 1026.43(e)(3) and 1026.32(b)(1)

Paragraph (e)(3)(i) applies to each type of qualified mortgage, (e)(5) included:

> a covered transaction is not a qualified mortgage unless the transaction's total points and fees, as defined in § 1026.32(b)(1), do not exceed

| Tier | Cite | 2026 loan amount | 2026 limit | 2027 loan amount | 2027 limit |
| --- | --- | --- | --- | --- | --- |
| A | (e)(3)(i)(A) | >= $137,958 | 3 percent of the total loan amount | >= $143,215 | 3 percent of the total loan amount |
| B | (e)(3)(i)(B) | >= $82,775 and < $137,958 | $4,139 | >= $85,929 and < $143,215 | $4,296 |
| C | (e)(3)(i)(C) | >= $27,592 and < $82,775 | 5 percent of the total loan amount | >= $28,643 and < $85,929 | 5 percent of the total loan amount |
| D | (e)(3)(i)(D) | >= $17,245 and < $27,592 | $1,380 | >= $17,902 and < $28,643 | $1,432 |
| E | (e)(3)(i)(E) | < $17,245 | 8 percent of the total loan amount | < $17,902 | 8 percent of the total loan amount |

Federal Register cites:

- 2026: 90 FR 57890 (2025-12-15), effective 2026-01-01. See comment 43(e)(3)(ii)-1.xii. The figures are also in eCFR Supplement I.
- 2027: FR Doc. 2026-25165, effective 2027-01-01. See comment 43(e)(3)(ii)-1.xiii. The document was on public inspection on the date read, with publication scheduled for 2026-12-10. The figures were read in that text. The volume and page (91 FR) are NOT VERIFIED.
- The rules say "For 2026" and "For 2027". The text does not name the event (application, rate set or consummation) that selects the year: NOT VERIFIED. Points and fees are those "known at or before consummation", thus the consummation date is the probable reading. Record this as an institution decision.

The test uses two different amounts (comment 43(e)(3)(i)-2). The tier comes from the loan amount, which is "the face amount of the note". A percentage limit applies to the total loan amount, "which may be different than the loan amount".

Total loan amount (1026.32(b)(4)(i)): start with "the amount financed, as determined according to § 1026.18(b)". Then deduct:

> any cost listed in § 1026.32(b)(1)(iii), (iv), or (vi) that is both included as points and fees under § 1026.32(b)(1) and financed by the creditor

### What points and fees include: 1026.32(b)(1), closed-end credit

Points and fees are the fees or charges below "that are known at or before consummation".

| Item | Cite | Treatment |
| --- | --- | --- |
| All items in the finance charge under 1026.4(a) and (b) | (b)(1)(i) | Included, with the six exclusions (A) to (F) |
| Interest or the time-price differential | (b)(1)(i)(A) | Excluded |
| Premium for a Federal or State agency guaranty or insurance against the consumer's default | (b)(1)(i)(B) | Excluded |
| Private mortgage insurance payable after consummation | (b)(1)(i)(C)(1) | Excluded, the full amount |
| Private mortgage insurance payable at or before consummation | (b)(1)(i)(C)(2) | Excluded up to the amount payable under section 203(c)(2)(A) of the National Housing Act, only if the premium is refundable pro rata and the refund is automatic at payoff. The excess is included |
| "Any bona fide third-party charge not retained by the creditor, loan originator, or an affiliate of either" | (b)(1)(i)(D) | Excluded, unless (b)(1)(i)(C), (iii) or (iv) requires inclusion |
| Up to two bona fide discount points | (b)(1)(i)(E) | Excluded if the rate without the discount does not exceed the APOR by more than one percentage point |
| Up to one bona fide discount point | (b)(1)(i)(F) | Excluded if no point was excluded under (E) and the rate without the discount does not exceed the APOR by more than two percentage points |
| Loan originator compensation, from the consumer or the creditor, "that can be attributed to that transaction at the time the interest rate is set" | (b)(1)(ii) | Included. Not included: a consumer payment to a mortgage broker already counted under (i); a broker payment to its employee; a creditor payment to its employee; a manufactured home retailer payment to its employee |
| Real-estate related fees listed in 1026.4(c)(7), "other than amounts held for future payment of taxes" | (b)(1)(iii) | Included, unless the charge is reasonable, the creditor receives "no direct or indirect compensation" for it, and it is not paid to an affiliate of the creditor |
| Premiums payable at or before consummation for credit life, credit disability, credit unemployment or credit property insurance; other life, accident, health or loss-of-income insurance "for which the creditor is a beneficiary"; debt cancellation or suspension coverage | (b)(1)(iv) | Included, optional or required, paid in cash or financed (comment 32(b)(1)(iv)-1) |
| "The maximum prepayment penalty ... that may be charged or collected under the terms of the mortgage loan" | (b)(1)(v) | Included |
| The total prepayment penalty that the consumer incurs when the current holder, its servicer or an affiliate refinances the existing loan | (b)(1)(vi) | Included |

The 1026.4(c)(7) fees are these five groups:

- Title examination, abstract, title insurance and survey.
- Document preparation.
- Notary and credit-report fees.
- Appraisal and inspection fees before closing, with pest and flood-hazard determinations.
- Amounts paid into escrow that are not finance charges.

Other rules:

- A bona fide discount point is "an amount equal to 1 percent of the loan amount paid by the consumer that reduces the interest rate" (1026.32(b)(3)(i)).
- A fee for an appraisal by an employee of the creditor is included. A reasonable fee to an independent appraiser is excluded (comments 32(b)(1)(i)-1, 32(b)(1)(iii)-1).
- Charges that the creditor pays are excluded, but not loan originator compensation under (b)(1)(ii). Seller's points are excluded (comment 32(b)(1)-2).
- The cure in (e)(3)(iii) for excess points and fees applies only to loans "consummated on or before January 10, 2021".

## 7. Small creditor portfolio qualified mortgage: 1026.43(e)(5)

Paragraph (e)(5)(i) starts: "Notwithstanding paragraph (e)(2) of this section, a qualified mortgage is a covered transaction" that meets all six conditions.

| No. | Cite | Condition |
| --- | --- | --- |
| 1 | (e)(5)(i)(A) | It "satisfies the requirements of paragraph (e)(2) of this section other than the requirements of paragraphs (e)(2)(v) and (vi)" |
| 2 | (e)(5)(i)(B)(1) | The creditor "Considers and verifies at or before consummation" the income or assets other than the value of the dwelling, "in accordance with paragraphs (c)(2)(i) and (c)(4)" |
| 3 | (e)(5)(i)(B)(2) | The creditor "Considers and verifies at or before consummation the consumer's current debt obligations, alimony, and child support in accordance with paragraphs (c)(2)(vi) and (c)(3)" |
| 4 | (e)(5)(i)(B)(3) | The creditor "Considers at or before consummation the consumer's monthly debt-to-income ratio or residual income and verifies the debt obligations and income used to determine that ratio in accordance with paragraph (c)(7)". The payment on the covered transaction "shall be determined in accordance with paragraph (e)(2)(iv) of this section instead of paragraph (c)(5)" |
| 5 | (e)(5)(i)(C) | The loan "is not subject, at consummation, to a commitment to be acquired by another person, other than a person that satisfies the requirements of paragraph (e)(5)(i)(D)" |
| 6 | (e)(5)(i)(D) | "the creditor satisfies the requirements stated in § 1026.35(b)(2)(iii)(B) and (C)" |

Condition 1 keeps four requirements of (e)(2): (i) the product restrictions, (ii) the 30-year term limit, (iii) the points and fees limit and (iv) the underwriting payment. It removes two: (v) the (e)(2) consider-and-verify text, which conditions 2 to 4 replace, and (vi) the price-based APR test. Comment 43(e)(5)-1 gives two examples of a loan that fails: a term of more than 30 years, and a balloon payment.

Debt-to-income ratio. The rule sets no fixed limit (comment 43(e)(5)-2):

> Section 1026.43(e)(5) does not prescribe a specific monthly debt-to-income ratio with which creditors must comply.

The creditor must calculate the ratio or the residual income under (c)(7), and verify the inputs under (c)(3) and (c)(4). There is one change: the payment on the covered transaction comes from (e)(2)(iv), not from (c)(5). Simultaneous loans, mortgage-related obligations, other debts, alimony and child support stay in total monthly debt obligations.

The (e)(5) text does not list employment status ((c)(2)(ii)) or credit history ((c)(2)(viii)). The author of this note concludes that these two factors belong to the general rule in (c) only.

### Small creditor test: 1026.35(b)(2)(iii)(B) and (C)

| Test | Cite | Rule | 2026 | 2027 |
| --- | --- | --- | --- | --- |
| Loan count | 35(b)(2)(iii)(B) | "the creditor and its affiliates together extended no more than 2,000 covered transactions ... secured by first liens, that were sold, assigned, or otherwise transferred to another person, or that were subject at the time of consummation to a commitment to be acquired by another person" | 2,000 | 2,000. The number is in the regulation text and has no index |
| Assets | 35(b)(2)(iii)(C) | "the creditor and its affiliates that regularly extended covered transactions ... secured by first liens, together, had total assets of less than" the threshold | Less than $2,785,000,000 on 2025-12-31 (91 FR 447; comment 35(b)(2)(iii)-1.iii.E) | Not published on the date read: NOT VERIFIED |

| Test | Period |
| --- | --- |
| Loan count | "During the preceding calendar year, or, if the application for the transaction was received before April 1 of the current calendar year, during either of the two preceding calendar years" |
| Assets | "As of the preceding December 31st, or, if the application for the transaction was received before April 1 of the current calendar year, as of either of the two preceding December 31sts" |

Points from the official interpretation:

- Loans that stay in portfolio do not count toward the 2,000. A transfer to an affiliate is a transfer to "another person" (comment 35(b)(2)(iii)-1.ii).
- The assets of an affiliate count only if the affiliate "regularly extended" first-lien covered transactions. That is more than five covered transactions in a calendar year (comment 35(b)(2)(iii)-1.iii.B).
- The Bureau adjusts the asset threshold each year and publishes it in comment 35(b)(2)(iii)-1.iii. The 2025 threshold was $2,717,000,000. The 2026 notice was published on 2026-01-07.
- Assets of less than $2,785,000,000 on 2025-12-31 satisfy the test "for purposes of any loan consummated in 2026 and for purposes of any loan consummated in 2027 for which the application was received before April 1, 2027" (comment 35(b)(2)(iii)-1.iii.E).
- The rural-or-underserved test in 35(b)(2)(iii)(A) is not a condition of (e)(5).

### Forward commitment and portfolio rules

Comment 43(e)(5)-3 is about a loan that a buyer will get under a forward commitment. Such a loan:

> does not satisfy the requirements of § 1026.43(e)(5), whether the forward commitment provides for the purchase and sale of the specific transaction or for the purchase and sale of transactions with certain prescribed criteria that the transaction meets.

A commitment to a person that also meets condition 6 is permitted.

Paragraph (e)(5)(ii) is the transfer rule. The loan:

> immediately loses its status as a qualified mortgage under paragraph (e)(5)(i) if legal title to the qualified mortgage is sold, assigned, or otherwise transferred to another person except when

| Cite | Exception |
| --- | --- |
| (e)(5)(ii)(A) | The transfer is "three years or more after consummation" |
| (e)(5)(ii)(B) | The transfer is to "a creditor that satisfies the requirements of paragraph (e)(5)(i)(D)" |
| (e)(5)(ii)(C) | The transfer follows a capital restoration plan or other action under 12 U.S.C. 1831o, the actions of a conservator, receiver or bankruptcy trustee, an order of a State or Federal agency that examines the creditor, or an agreement with such an agency |
| (e)(5)(ii)(D) | The transfer follows a merger or an acquisition of or by the creditor |

After a transfer three years or more after consummation, the loan stays a qualified mortgage "throughout its life" (comment 43(e)(5)-7). The exceptions apply to later transfers also (comment 43(e)(5)-6). After a loss of status, the transferee has no presumption, unless the loan meets a different qualified mortgage definition (comment 43(e)(5)-5).

## 8. Balloon-payment qualified mortgages and prepayment penalties, in brief

Under paragraph (f), a small creditor can make a qualified mortgage with a balloon payment. The conditions are:

- The loan meets (e)(2)(i)(A), (e)(2)(ii) and (e)(2)(iii).
- The creditor determines that the consumer can make all scheduled payments, with mortgage-related obligations and without the balloon payment.
- The creditor considers and verifies the same items as in (e)(5).
- The scheduled payments are substantially equal, on an amortization period of 30 years or less. The interest rate does not increase. The loan term is five years or longer.
- The forward commitment and transfer rules are the same as in (e)(5).
- The creditor meets 1026.35(b)(2)(iii)(A), (B) and (C). Test (A) is the rural-or-underserved test, which (e)(5) does not use.

Under paragraph (g), a covered transaction "must not include a prepayment penalty unless" all of these are true:

- The law otherwise permits the penalty.
- The APR "cannot increase after consummation".
- The loan is a qualified mortgage under (e)(2), (e)(4), (e)(5), (e)(6) or (f).
- The loan is not a higher-priced mortgage loan under 1026.35(a).

The penalty "Must not apply after the three-year period following consummation". The maximum is 2 percent of the prepaid balance in the first two years and 1 percent in the third year. The creditor must also offer an alternative loan with no prepayment penalty ((g)(3)). The maximum penalty counts in points and fees (1026.32(b)(1)(v)).

## 9. Record retention: 1026.25(c)(3)

> a creditor shall retain evidence of compliance with § 1026.43 of this regulation for three years after consummation of a transaction covered by that section.

Paper copies are not necessary, but "the creditor must be able to reproduce such records accurately". If the creditor used a Form W-2, it "must be able to reproduce the IRS Form W-2 itself, and not merely the income information that was contained in the form" (comment 25(c)(3)-1). If the loan has a prepayment penalty, keep the evidence of the alternative offer (comment 25(c)(3)-2).

This period and the three-year period in (e)(5)(ii)(A) have the same length. They are different rules.

## 10. HMDA debt-to-income data point: 12 CFR 1003.4(a)(23)

The institution reports:

> Except for purchased covered loans, the ratio of the applicant's or borrower's total monthly debt to the total monthly income relied on in making the credit decision.

Regulation C gives no calculation. It does not tell an institution to calculate the ratio or to rely on it (comment 4(a)(23)-4). If the institution calculated two ratios, it reports the ratio on which it relied (comment 4(a)(23)-1).

| Case | Report | Comment |
| --- | --- | --- |
| The ratio was a factor in the credit decision. This includes a ratio that was not the deciding factor, and an application denied for a different reason | The ratio | 4(a)(23)-2 |
| File closed for incompleteness, or application withdrawn before a credit decision, "even if the financial institution had calculated the ratio" | Not applicable | 4(a)(23)-3 |
| Credit decision made with no reliance on a debt-to-income ratio | Not applicable | 4(a)(23)-4 |
| Applicant and co-applicant are not natural persons | Not applicable | 4(a)(23)-5 |
| Multifamily dwelling | Not applicable | 4(a)(23)-6 |
| Purchased covered loan | Not applicable | 4(a)(23)-7 |
| Transaction partially exempt under 1003.3(d) | Not required | 4(a)(23)-1 |

The partial exemption in 1003.3(d) is for insured depository institutions and insured credit unions only. The regulation and the comments use the words "not applicable". The code "NA" and the number format are in the HMDA Filing Instructions Guide. That guide was not read: NOT VERIFIED.

The author of this note concludes: when the product uses the (e)(5) test, a decided application usually has a ratio on which the institution relied. "Not applicable" is then correct only in the cases in the table.

## 11. Amendments in 2024, 2025 and 2026

| Change | Cite | Effect on this note |
| --- | --- | --- |
| Annual threshold adjustments for 2025, 2026 and 2027 | 89 FR 95080 (2024-12-02); 90 FR 57890 (2025-12-15); FR Doc. 2026-25165 | The dollar figures in sections 5 and 6. Commentary only |
| Asset-size threshold for 2025 and 2026 | 89 FR 104398 (2024-12-23); 91 FR 447 (2026-01-07) | The asset figure in section 7. Commentary only |
| PACE final rule (Property Assessed Clean Energy financing) | 90 FR 2434 (2025-01-10), effective 2026-03-01 | Added 1026.43(b)(14), (b)(15) and (i), and 1026.35(b)(2)(i)(E). A PACE transaction "is not a qualified mortgage". Payments on a pre-existing PACE transaction are property taxes (comment 43(b)(8)-2) |
| Statement on Ability To Repay and Immigration Status | 91 FR 34607 (2026-06-08) | Guidance on expected income under (c)(1) and (c)(2). It says that it "does not have the force or effect of law". The rule text did not change |
| Technical correction in the 2027 adjustment rule | FR Doc. 2026-25165 | Corrects a 2025 figure in comment 43(e)(3)(ii)-1.xi.D. The 2026 and 2027 figures did not change |

No other amendment was found. The search had two parts:

- The eCFR version history. The last change to 1026.43 and to 1026.35 was on 2026-03-01 (the PACE rule). Sections 1026.32, 1026.25 and 1003.4 have no change after 2023-01-01.
- A Federal Register search of Bureau documents from 2024-01-01 for "Regulation Z", "qualified mortgage" and "ability-to-repay". No other document amends 1026.43(c), (e)(1), (e)(2), (e)(5), (f) or (g), 1026.32(b)(1), 1026.25(c)(3) or 1003.4(a)(23).

Two comments have old wording. Comment 43(e)(1)(ii)-1 refers to a "debt-to-income standard in § 1026.43(e)(2)(vi)". Comment 43(e)(5)-10 has an example with "more than 500 covered transactions". The regulation text controls: (e)(2)(vi) is the price-based test, and the loan count is 2,000.

## 12. Test cases that follow from the text

The official examples show whole dollars. They say that "all amounts are calculated using non-rounded values". In the Origin column, "official" means "from the official interpretation" and "derived" means "derived by the author of this note".

| No. | Inputs | Expected result | Cite | Origin |
| --- | --- | --- | --- | --- |
| 1 | Fixed rate, loan amount $200,000, 30 years, 7 percent | Monthly principal and interest $1,331 (unrounded $1,330.60). The same payment is correct for (c)(5) and for (e)(2)(iv) | Comments 43(c)(5)(i)-5.i, 43(e)(2)(iv)-7.i | Official. The unrounded value is derived |
| 2 | Adjustable rate, $200,000, 30 years. Rate 6 percent for five years, then index plus 3 percent margin. Index at consummation 4.5 percent | Fully indexed rate 7.5 percent. The (c)(5) payment is $1,398, not the scheduled $1,199 | Comment 43(c)(5)(i)-5.ii | Official |
| 3 | Adjustable rate, $200,000, 30 years. Rate 5 percent for three years, then index plus 3 percent, annual cap 2 percent, lifetime cap 9 percent | Maximum rate in the first five years: 9 percent. The (e)(2)(iv) payment is $1,609 ($200,000 over 30 years) or $1,564 ($188,218 over 312 months). An (e)(5) ratio uses this payment | Comments 43(e)(2)(iv)-7.ii, 43(e)(5)-2 | Official |
| 4 | Fixed rate, $180,000, 30 years, 6.5 percent. Property tax $2,400 each year. Required property insurance $1,200 each year. Car loan $350 each month. Student loan $150 each month. Verified income $6,000 each month. No simultaneous loan | Principal and interest $1,137.72. Mortgage-related obligations $300.00. Total monthly debt obligations $1,937.72. Debt-to-income ratio 32.30 percent. Residual income $4,062.28. No regulatory limit applies | 1026.43(c)(7), (e)(5)(i)(B)(3) | Derived |
| 5 | Crop income of $84,000 each year, received in a small number of months | Total monthly income can be $7,000 | Comment 43(c)(2)(i)-4 | Rule official, numbers derived |
| 6 | Homeowners association special assessment of $1,200, paid in twelve installments after consummation | Include $100 each month in mortgage-related obligations. A flood premium paid each three years is divided by 36 | Comment 43(c)(2)(v)-4.iii and -4.iv | Official |
| 7 | 2026 figures. Loan amount $137,958. Total loan amount $135,000 | Tier A. The limit is 3 percent of $135,000 = $4,050.00. Points and fees of $4,100 fail | 1026.43(e)(3)(i)(A); comments 43(e)(3)(i)-2, 43(e)(3)(ii)-1.xii | Derived |
| 8 | 2026 figures. Loan amount $137,957. Total loan amount $135,000 | Tier B. The limit is $4,139. Points and fees of $4,100 pass. The total loan amount has no effect | 1026.43(e)(3)(i)(B); comment 43(e)(3)(ii)-1.xii | Derived |
| 9 | Loan amount $140,000 | 2026 figures: tier A, 3 percent of the total loan amount. 2027 figures: tier B, $4,296 | Comments 43(e)(3)(ii)-1.xii and -1.xiii | Derived |
| 10 | Small creditor portfolio loan with (a) a balloon payment, (b) a term of 31 years, or (c) interest-only payments | Not a qualified mortgage under (e)(5) in each case | Comments 43(e)(5)-1, 43(e)(2)(i)-2 | (a) and (b) official. (c) derived from (e)(2)(i)(B) |
| 11 | First-lien (e)(5) qualified mortgage. APOR 6.50 percent on the date the rate is set. APR (a) 9.99 percent, (b) 10.00 percent | (a) Spread 3.49: not higher-priced, safe harbor. (b) Spread 3.50: higher-priced, rebuttable presumption | 1026.43(b)(4), (e)(1)(i)(A), (e)(1)(ii)(A) | Derived |
| 12 | A small creditor makes a loan that meets the criteria of an investor. The creditor has an agreement to sell loans to that investor after consummation. The investor is not a small creditor | Not a qualified mortgage under (e)(5) | Comment 43(e)(5)-3 | Official |
| 13 | An (e)(5) qualified mortgage is transferred (a) six months after consummation to a creditor that meets the small creditor test, (b) six months after consummation to a person that does not, (c) three years after consummation to any person | (a) Keeps its status. (b) Loses its status immediately. (c) Keeps its status for its life | 1026.43(e)(5)(ii); comments 43(e)(5)-6, -7, -8 | Official |
| 14 | Creditor and affiliates had assets of $2,600,000,000 on 2024-12-31 and $2,900,000,000 on 2025-12-31. Loan consummated in 2026. Application received (a) 2026-03-15, (b) 2026-04-01 | (a) Asset test met: the 2024-12-31 assets are less than $2,717,000,000. (b) Asset test not met: the 2025-12-31 assets are not less than $2,785,000,000 | 1026.35(b)(2)(iii)(C); comment 35(b)(2)(iii)-1.iii.D and .E | Rule official, numbers derived |
| 15 | (a) Construction loan, initial term 12 months, renewable for 12 months. (b) Loan primarily for an agricultural purpose, secured by the farm dwelling. (c) Application withdrawn before a credit decision, after the lender calculated a debt-to-income ratio | (a) Exempt from (c) through (f). (b) Not subject to 1026.43. (c) The HMDA debt-to-income ratio is "not applicable" | Comments 43(a)(3)-1, 43(a)-1; comment 4(a)(23)-3 to 1003.4 | Official |

## Items that are NOT VERIFIED

- The 2027 asset threshold for 1026.35(b)(2)(iii)(C). The Bureau had not published it on the date read.
- The Federal Register volume and page of the 2027 threshold adjustment rule (FR Doc. 2026-25165). The figures are verified.
- The event that selects the 2026 or the 2027 figures for points and fees.
- The HMDA Filing Instructions Guide code and format for the debt-to-income ratio.
- The body of the PACE final rule. Only its abstract, its dates and the resulting eCFR text were read.
