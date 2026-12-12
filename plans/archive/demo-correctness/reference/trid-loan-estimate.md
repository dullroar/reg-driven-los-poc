# TRID Loan Estimate: content, good faith tolerances, revised estimates

This note gives coding agents the rule text they need to build the structured content of the Loan Estimate and the closing-cost tolerance calculation. It covers 12 CFR 1026.37 (content), 1026.19(e)(1)(vi) (shopping and the written list), 1026.19(e)(3) and (e)(4) (good faith, tolerances, revised estimates) and 1026.19(f)(2)(v) (refund). It covers closed-end consumer credit secured by real property, fixed rate and adjustable rate, purchase and refinance. It does not cover the page layout of form H-24, reverse mortgages, or the Closing Disclosure content. It is a working summary. It is not legal advice.

Date read: 2026-12-09

## Sources

All rule text and all official interpretations in this note were read from the eCFR point-in-time API, version date 2026-12-07 (eCFR reported Title 12 current through 2026-12-07). The eCFR is the government's continuously updated edition. It is not the official legal edition of the CFR. The CFPB interactive pages (consumerfinance.gov) were reachable but were not read. Cornell LII was not used.

| Section | URL read |
| --- | --- |
| 12 CFR 1026.37 | https://www.ecfr.gov/api/versioner/v1/full/2026-12-07/title-12.xml?part=1026&section=1026.37 |
| 12 CFR 1026.19 | https://www.ecfr.gov/api/versioner/v1/full/2026-12-07/title-12.xml?part=1026&section=1026.19 |
| 12 CFR 1026.2, 1026.3, 1026.4, 1026.17, 1026.43 (definitions used below) | same URL pattern, `section=1026.2` and so on |
| Supplement I to Part 1026 (official interpretations: comments to 19(e), 19(f)(2), 37) | https://www.ecfr.gov/api/versioner/v1/full/2026-12-07/title-12.xml?part=1026&appendix=Supplement%20I%20to%20Part%201026 |
| Amendment history | https://www.ecfr.gov/api/versioner/v1/versions/title-12.json?part=1026&section=1026.37 (and `section=1026.19`) |
| Final rules for part 1026 since 2024 | https://www.federalregister.gov/api/v1/documents.json (search: CFR title 12, part 1026, type RULE, from 2024-01-01) |

Comment cites use the official form, for example "comment 19(e)(3)(ii)-2".

### NOT VERIFIED (not read)

- Form H-24 (Loan Estimate), form H-27 (written list model) and all of appendix H. Letter designations other than "D" and "I" are NOT VERIFIED.
- Appendix D and comments app. D-7 (construction loans).
- 12 CFR 1026.38 (Closing Disclosure) except comment 38(h)(3)-2.i.
- 12 CFR 1026.22 and appendix J (APR calculation and APR accuracy).
- Comment 17(c)(1)-10 beyond its first paragraphs (interest for adjustable rate loans).
- Commentary to 1026.43(b)(8), 1026.32(b)(5) (affiliate), 1026.20(a) (refinancing), Regulation X 12 CFR 1024.2 (federally related mortgage loan, settlement).
- Comments to 37(o)(5) and the later examples of comment 37(c)(1)(ii)(B)-2.

## 0. Scope and definitions that the calculations use

- Scope, 1026.19(e)(1)(i): "In a closed-end consumer credit transaction secured by real property or a cooperative unit, other than a reverse mortgage subject to § 1026.33, the creditor shall provide the consumer with good faith estimates of the disclosures in § 1026.37."
- Exemption, 1026.3(a)(1): Regulation Z does not apply to "An extension of credit primarily for a business, commercial or agricultural purpose." Comment 3(a)-8 says the exemption also applies to real property that includes a dwelling "(for example, the purchase of a farm with a homestead) if the transaction is primarily for agricultural purposes." A Farm Credit lender must decide the purpose before it applies this note.
- Application, 1026.2(a)(3)(ii): six items. They are the consumer's name, income, social security number to obtain a credit report, the property address, an estimate of the value of the property, and the loan amount sought.
- Business day, 1026.2(a)(6). There are two definitions.
  - General: "a day on which the creditor's offices are open to the public for carrying on substantially all of its business functions."
  - Specific: "all calendar days except Sundays and the legal public holidays specified in 5 U.S.C. 6103(a)". The specific definition applies to 1026.19(e)(1)(iii)(B), (e)(1)(iv), (e)(2)(i)(A), (e)(4)(ii), (f)(1)(ii) and (f)(1)(iii).
  - All other paragraphs of 1026.19(e) use the general definition. This includes (e)(1)(iii)(A), (e)(3)(iv)(D), (e)(3)(iv)(E) and (e)(4)(i).
- Consummation, 1026.2(a)(13): "the time that a consumer becomes contractually obligated on a credit transaction."
- Good faith in general, 1026.17(c)(2)(i) and comment 19(e)(1)(i)-1: if information is unknown, the creditor uses "the best information reasonably available" and exercises due diligence.
- Not applicable items, comment 37-1: do not delete an item and do not print "N/A". Leave the item blank. Exception: the adjustable payment table and the adjustable interest rate table must be excluded when they do not apply.

## 1. 12 CFR 1026.37, content of the Loan Estimate

### 1.1 Rounding, 1026.37(o)(4) (applies to all tables below)

| Rule | Text or effect |
| --- | --- |
| (o)(4)(i)(A) whole dollar | Dollar amounts in (b)(6), (b)(7), (c)(1)(iii), (c)(2)(ii), (c)(2)(iii), (c)(4)(ii), (f), (g), (h), (i) and (l) "shall be rounded to the nearest whole dollar". |
| (o)(4)(i)(A) exceptions | The per-diem amount in (g)(2)(iii) and the monthly amounts in (g)(3)(i) through (iii) and (g)(3)(v) "shall not be rounded". Comment 37(o)(4)(i)(A)-1: these amounts "do not include partial cents" and are "rounded or truncated to the nearest whole cent". |
| (o)(4)(i)(B) loan amount | The (b)(1) amount "shall not be rounded, and if the amount is a whole number then the amount disclosed shall be truncated at the decimal point." |
| (o)(4)(i)(C) total payment | The (c)(2)(iv) total is rounded to the whole dollar "if any of the component amounts are required ... to be rounded". |
| (o)(4)(ii) percentages | Percentages in (b)(2), (b)(6), (f)(1)(i), (g)(2)(iii), (j), (l)(2) and (l)(3) are disclosed "by rounding the exact amounts to three decimal places and then dropping any trailing zeros". |
| Comment 37(o)(4)-1 | All other amounts are not rounded. Use decimal places. So (b)(3) and a single (c)(2)(i) principal and interest payment show cents. |
| Comment 37(o)(4)-2 totals | A rounded total of components that are not rounded: add the unrounded components, then round. A rounded total of components that are rounded: add the rounded components. Example: the (f)(1) to (f)(3) subtotals use the rounded line amounts. Exception: the (l) amounts use unrounded numbers. |
| Half dollars | Comment 37(o)(4)(i)(A)-1: $164.50 becomes $165 and $164.49 becomes $164. The text gives no rule for negative amounts. |

Note: comment 37(f)(1)-1 says the points percentage is "an exact number up to two or three decimal places". Paragraph (o)(4)(ii) says three. Use (o)(4)(ii).

### 1.2 1026.37(a) General information

All items apply to all loans.

| Cite | Item | Data needed | Rule |
| --- | --- | --- | --- |
| (a)(1), (a)(2) | Form title, form purpose | Constants | "Loan Estimate". "Save this Loan Estimate to compare with your Closing Disclosure." |
| (a)(3) | Creditor | Name and address | |
| (a)(4) | Date Issued | Date the creditor mails or delivers the form | |
| (a)(5) | Applicants | Name and mailing address of each consumer | |
| (a)(6) | Property | Address with zip code. If no address, the location with zip code | A zip code is always required (comment 37(a)(6)-1). List all properties that secure the loan |
| (a)(7) | Sale Price, or Prop. Value | With a seller: contract sale price. Without a seller: estimated value | Use the creditor's own estimate or appraisal if it has one. If not, the consumer's estimate (comment 37(a)(7)-1) |
| (a)(8) | Loan Term | Term to maturity in months | Whole years: "N years". More than 24 months and not whole years: "15 yr. 5 mo." for 185 months. Less than 24 months and not whole years: "16 mo.". 12 months: "1 year" (comment 37(a)(8)-1) |
| (a)(9) | Purpose | Intended use | Test in order: "Purchase", "Refinance" (refinances an existing obligation secured by the same property), "Construction", "Home Equity Loan" |
| (a)(10)(i) | Product | Rate type | "Adjustable Rate" if the rate may increase and the future rates are not known at consummation. "Step Rate" if the changes are known. If not, "Fixed Rate" |
| (a)(10)(ii) to (iv) | Product feature and periods | Features, introductory period, first adjustment period | Show only the first feature that applies, before the product, in this order: Negative Amortization, Interest Only, Step Payment, Balloon Payment, Seasonal Payment. Examples (comment 37(a)(10)-1, -2): "5/3 Adjustable Rate", "0/3 Adjustable Rate", "5 Year Interest Only, Fixed Rate". A period of 31 months is "2.58". A period of 18 months is "18 mo." |
| (a)(11) | Loan Type | Guarantee or insurance | "Conventional", "FHA", "VA", or "Other" with a short description |
| (a)(12) | Loan ID # | Identifier | Unique for each transaction |
| (a)(13) | Rate Lock | Locked yes or no. If yes: date, time, time zone when the lock ends | Also the date, time and time zone "at which estimated closing costs expire". After the consumer indicates intent to proceed, this expiry is blank on revised estimates (comment 37(a)(13)-4) |

### 1.3 1026.37(b) Loan terms

| Cite | Item | Data needed | Calculation or rounding |
| --- | --- | --- | --- |
| (b)(1) | Loan Amount | "the face amount of the note" | Not rounded. Drop ".00" |
| (b)(2) | Interest Rate | Rate at consummation | Adjustable rate, rate not known: "the fully-indexed rate", the index value plus the margin. Percentage rule |
| (b)(3) | Principal & Interest | Initial periodic payment | Label starts with the unit-period ("Monthly"). Not rounded |
| (b)(4) | Prepayment Penalty | Yes or no | "a charge imposed for paying all or part of a transaction's principal before the date on which the principal is due" |
| (b)(5) | Balloon Payment | Yes or no | "a payment that is more than two times a regular periodic payment." Includes loans with only one or two payments. A final payment that differs only by cent rounding is not a balloon (comment 37(b)(5)-1.iv) |
| (b)(6) | "Can this amount increase after closing?" | Yes or no for (b)(1), (b)(2), (b)(3) | If yes, the next two rows. Whole dollar. Percentage rule. A plain fixed rate loan answers no three times. The loan amount detail, (b)(6)(i), applies only to negative amortization |
| (b)(6)(ii) | Interest rate detail | Adjustment frequency. Date of first adjustment. Maximum rate. First date at the maximum | Adjustable rate and step rate. Only the first frequency. Refers to the (j) table |
| (b)(6)(iii) | Payment detail | Adjustment frequency. Due date of first adjusted payment. Maximum payment. Date it can first occur. End of an interest only period | Refers to the (i) table if a change is not caused by the rate |
| (b)(7) | "Does the loan have these features?" | (i) Maximum prepayment penalty and when the penalty period ends. (ii) Maximum balloon payment and its due date | Whole dollar |
| (b)(8) | Timing | Dates are year numbers | (b)(6)(ii): count from the date interest for the first scheduled payment begins to accrue. (b)(6)(iii), (b)(7)(ii): from the due date of the initial payment. (b)(7)(i): from consummation. A change at the start of month 61 is "year 6" (comment 37(b)(8)-1) |

### 1.4 1026.37(c) Projected payments

| Cite | Item | Rule |
| --- | --- | --- |
| (c)(1)(i) | Columns | The initial payment is the first column. A new column starts when: (A) the principal and interest payment may change, (B) a scheduled balloon payment occurs, (C) the creditor must automatically terminate mortgage insurance, (D) the anniversary after more than one payment change in one year. A plain fixed rate loan without mortgage insurance has one column |
| (c)(1)(ii) | Limit | Not more than four columns. Later events merge into one range. A final balloon payment always has its own column |
| (c)(1)(iii) | Ranges | Minimum and maximum of principal and interest and of the total. Required for adjustable rate columns after the first (comment 37(c)(1)(iii)(C)-1). Whole dollar |
| (c)(2)(i) | Principal & Interest | Add "only interest" if applicable. Adjustable rate maximum: the rate rises as fast as the caps allow. Minimum: the rate falls as fast as allowed. With no floor, "the minimum interest rate is equal to the margin" (comment 37(c)(2)(i)-1) |
| (c)(2)(ii) | Mortgage Insurance | Maximum premium, same unit-period. Whole dollar. "0" if not required. "-" after termination |
| (c)(2)(iii) | Escrow | Amount paid into escrow. Whole dollar. "0" if no escrow account |
| (c)(2)(iv) | Estimated Total Monthly Payment | Sum of (i) to (iii). Add exact principal and interest to the rounded other amounts, then round |
| (c)(3) | Subheadings | Each column states its years, in whole years from the due date of the initial payment. A mid-year change starts in the next year (comment 37(c)(3)(ii)-1). A final balloon: "Final Payment" |
| (c)(4) | Taxes, Insurance & Assessments | Monthly sum of the 1026.43(b)(8) charges, without mortgage insurance, "even if no escrow account" exists. Whole dollar. State which parts are included and whether each is in escrow |
| (c)(5) | Basis | Property taxes: taxable assessed value after consummation, with known improvements. Insurance: replacement cost in the first year |

1026.43(b)(8) lists: property taxes; creditor-required premiums in 1026.4(b)(5), (7), (8), (10); condominium, cooperative or homeowners association fees and special assessments; ground rent; leasehold payments.

### 1.5 1026.37(d) and (e)

- (d)(1): "Closing Costs" equals the (g)(6) total, shown with Loan Costs (f)(4), Other Costs (g)(5) and Lender Credits (g)(6)(ii). "Cash to Close" equals (h)(1)(viii).
- (d)(2): optional alternative without a seller. It shows (h)(2)(iv) and "from" or "to" the consumer. Use it only with the (h)(2) table.
- (e): a statement with the address www.consumerfinance.gov/mortgage-estimate.

### 1.6 1026.37(f) Loan costs and (g) Other costs

All dollar amounts are whole dollars, except the per-diem and monthly escrow amounts. Each subtotal is the sum of its rounded lines.

| Cite | Item | Data and rule | Maximum lines |
| --- | --- | --- | --- |
| (f)(1) | Origination Charges | Each amount the consumer pays "to each creditor and loan originator for originating and extending the credit". Points are the first line, as a percentage and a dollar amount: "____% of Loan Amount (Points)". Blank if no points | 13 |
| (f)(2) | Services You Cannot Shop For | Required services from persons other than the creditor or mortgage broker, for which the consumer cannot shop | 13 |
| (f)(3) | Services You Can Shop For | Required services from other persons, for which the consumer can shop under 1026.19(e)(1)(vi)(A) | 14 |
| (f)(4) | Total Loan Costs | Sum of the three subtotals. This is "D" | |
| (g)(1) | Taxes and Other Government Fees | Line 1 "Recording Fees and Other Taxes": recording fees and other government fees and taxes. Line 2 "Transfer Taxes": transfer taxes the consumer pays | 2 |
| (g)(2) | Prepaids | "Homeowner's Insurance Premium ( ____ months)", "Mortgage Insurance Premium ( ____ months)", "Prepaid Interest ( ______ per day for ____ days @____ %)", "Property Taxes ( ____ months)". The rate is the (b)(2) rate | 4 plus 3 |
| (g)(3) | Initial Escrow Payment at Closing | Homeowner's insurance, mortgage insurance, property taxes: amount per month, number of months, total | 3 plus 5 |
| (g)(4) | Other | Other amounts the consumer is likely to pay at closing that the creditor knows. Separate insurance or warranty products end with "(optional)" | 5 |
| (g)(5) | Total Other Costs | Sum of the (g)(1) to (g)(4) subtotals. This is "I" | |
| (g)(6) | Total Closing Costs | (i) "D + I". (ii) "Lender Credits" as a negative number, blank if none. Then the sum | |

- Order, (f)(5) and (g)(7): prescribed lines first, then alphabetical order. Title insurance and closing items start with "Title —".
- Overflow, (f)(6) and (g)(8): the last line becomes "Additional Charges". Only (f)(3) may use an addendum.
- Recording fee or transfer tax (comments 37(g)(1)-1, -3): a recording fee depends on the document type or page count. A transfer tax depends on the loan amount or sale price. The local name does not decide the class.
- Lender credits (comment 19(e)(3)(i)-5): the (g)(6)(ii) amount is the sum of specific and non-specific lender credits.

### 1.7 1026.37(h) Calculating cash to close

All amounts are whole dollars.

| Cite | Item | Calculation |
| --- | --- | --- |
| (h)(1)(i) | Total Closing Costs | The (g)(6) amount |
| (h)(1)(ii) | Closing Costs Financed | Comment 37(h)(1)(ii)-1: loan amount minus the estimated total of payments to third parties not shown in (f) and (g). That total includes the sale price. Zero or negative result: $0. Positive result: a negative number, limited to the (g)(6) total |
| (h)(1)(iii) | Down Payment/Funds from Borrower | Purchase: sale price minus (loan amount plus existing loans assumed). Refinance, and purchase where that sum exceeds the sale price: the (h)(1)(v) calculation |
| (h)(1)(iv) | Deposit | Purchase: the earnest money, as a negative number. Other transactions: $0 |
| (h)(1)(v) | Funds for Borrower | Result = total existing debt satisfied minus (loan amount plus existing loans assumed, "excluding any closing costs financed"). Positive: show it in (iii), $0 here. Negative: show it here as a negative number, $0 in (iii) |
| (h)(1)(vi) | Seller Credits | Amount the seller pays toward loan costs and other costs, as a negative number |
| (h)(1)(vii) | Adjustments and Other Credits | Adjustments that need more funds are positive. Credits from persons other than the creditor and seller are negative |
| (h)(1)(viii) | Cash to Close | Sum of (i) to (vii). Positive: the consumer pays. Negative: the consumer receives |
| (h)(2) | Alternative table (optional, no seller) | Loan Amount. Total Closing Costs with the opposite sign. Total Payoffs and Payments. Cash to Close = sum of the three, "from" or "to". Closing Costs Financed = Loan Amount plus Payoffs and Payments, only if greater than zero, limited to the (g)(6) total |

### 1.8 1026.37(i) to (n)

| Cite | Item | Data and rule | Applies to |
| --- | --- | --- | --- |
| (i) | Adjustable Payment (AP) Table | Four yes or no questions (interest only, optional, step, seasonal payments) with periods. Then "First Change/Amount", "Subsequent Changes", "Maximum Payment". Whole dollar | Only if the principal and interest payment may change for a reason other than the rate, or the loan has seasonal payments. If not, "this table shall not appear" (comment 37(i)-1). Not for a plain fixed rate or plain adjustable rate loan |
| (j) | Adjustable Interest Rate (AIR) Table | "Index + Margin" (adjustable rate) or "Interest Rate Adjustments" (step rate only). "Initial Interest Rate". "Minimum/Maximum Interest Rate". Change Frequency: "First Change" (month, counted from the date interest for the first payment begins to accrue), "Subsequent Changes". Limits on Interest Rate Changes: "First Change", "Subsequent Changes" (the greatest later limit). Percentage rule | Only if the rate may increase after consummation. Not permitted for a fixed rate loan (comment 37(j)-1) |
| (k) | Contact information | Lender and mortgage broker: name, NMLS ID or license ID. Loan officer: name, NMLS ID or license ID, email, phone | All |
| (l)(1) | In 5 Years | (i) Sum of principal, interest, mortgage insurance and loan costs "scheduled to be paid through the end of the 60th month after the due date of the first periodic payment". Loan costs are the (f) costs. (ii) Principal paid in the same period. Use unrounded components, then round to the whole dollar | All |
| (l)(2) | Annual Percentage Rate (APR) | Percentage rule. Calculation NOT VERIFIED | All |
| (l)(3) | Total Interest Percentage (TIP) | "The total amount of interest that the consumer will pay over the life of the loan, expressed as a percentage of the amount of credit extended". Include prepaid interest (comment 37(l)(3)-1). Percentage rule | All |
| (m)(1) | Appraisal | Three statements about the appraisal and the copy | Transactions subject to 15 U.S.C. 1639h or 1691(e) |
| (m)(2), (4), (6) | Assumption, Late Payment, Servicing | Whether a later buyer may assume the loan. The late charge (amount or percentage) and the number of days late. Whether the creditor intends to service the loan | All |
| (m)(3) | Homeowner's Insurance | Statement | Creditor's option |
| (m)(5) | Refinance | "Refinancing this loan will depend on your future financial situation, the property value, and market conditions. You may not be able to refinance this loan." | All |
| (m)(7) | Liability after Foreclosure | Statement about loss of State law protections | Refinance purpose only. Not permitted on other loans (comment 37(m)(7)-1) |
| (m)(8) | Construction loans | Statement that the creditor may issue a revised disclosure "any time prior to 60 days before consummation" | Optional. New construction |
| (n) | Signature statement | With a signature line, "Confirm Receipt": "By signing, you are only confirming that you have received this form. You do not have to accept this loan because you have signed or received this form." Without a line, "Loan Acceptance": "You do not have to accept this loan because you have received this form or signed a loan application." | All, one of the two |

### 1.9 1026.37(o) Form of disclosures, and (p)

- (o)(1) to (o)(3): only the (a) to (n) information, in the order of form H-24. Labels keep the word "estimated" where form H-24 has it. Federally related mortgage loans must use form H-24.
- (o)(4): rounding. See 1.1.
- (o)(5): replace "monthly" with the true unit-period (for example quarterly). Translation, logo, business card and administrative codes are permitted.
- (p): PACE transactions only. Out of scope. See section 5.

## 2. 12 CFR 1026.19(e)(1)(vi), shopping and the written list

| Cite | Rule |
| --- | --- |
| (e)(1)(vi)(A) | "A creditor permits a consumer to shop for a settlement service if the creditor permits the consumer to select the provider of that service, subject to reasonable requirements." |
| Comment 19(e)(1)(vi)-1 | It is not shopping if the consumer must choose a provider from the creditor's list |
| (e)(1)(vi)(B) | The Loan Estimate must identify the services for which the consumer can shop. These are the (f)(3) lines |
| (e)(1)(vi)(C) | The creditor gives "a written list identifying available providers of that settlement service and stating that the consumer may choose a different provider". "at least one available provider for each settlement service" |
| Comment 19(e)(1)(vi)-3, -4 | The list must match the (f)(3) services. Each provider needs enough contact data, "such as the name under which the provider does business and the provider's address and telephone number". Estimated fee amounts on the list are optional |
| Timing | The list is separate from the Loan Estimate but follows the same timing, (e)(1)(iii): not later than the third business day after the creditor receives the application (general business day), and not later than the seventh business day before consummation (specific business day) |

Data for each list entry: service name (same as the (f)(3) label), provider name, address, telephone. Data for the list: the statement that the consumer may choose a different provider, and the date provided.

## 3. 12 CFR 1026.19(e)(3), good faith and tolerances

### 3.1 The three classes

General rule, (e)(3)(i): an estimate is in good faith "if the charge paid by or imposed on the consumer does not exceed the amount originally disclosed", except as (ii) to (iv) provide. This is the zero tolerance class. It is the default.

| Class | Cite | Charges |
| --- | --- | --- |
| Zero tolerance (each charge) | (e)(3)(i), comment 19(e)(3)(i)-1 | Fees paid to the creditor. Fees paid to a mortgage broker. Fees paid to an affiliate of the creditor or a mortgage broker. Fees paid to an unaffiliated third party if the consumer was not permitted to shop. Transfer taxes. Lender credits (a smaller credit is an increased charge, comment 19(e)(3)(i)-5). All charges that are not in the two classes below |
| 10 percent aggregate | (e)(3)(ii), comments 19(e)(3)(ii)-1, -3, -4 | Recording fees. Charges for third-party services where (B) the charge "is not paid to the creditor or an affiliate of the creditor" and (C) "The creditor permits the consumer to shop". This includes the case where the consumer does not choose, or chooses a provider on the written list |
| No limit, best information | (e)(3)(iii) | "(A) Prepaid interest; (B) Property insurance premiums; (C) Amounts placed into an escrow, impound, reserve, or similar account; (D) Charges paid to third-party service providers selected by the consumer ... that are not on the list ...; and (E) Property taxes and other charges paid for third-party services not required by the creditor." |

Rules for the no limit class: the estimate must be "consistent with the best information reasonably available to the creditor at the time it is disclosed". The charges must be bona fide. This class applies "even if such charges are paid to the creditor or affiliates of the creditor". An unreasonably low estimate moves the charge to zero tolerance (comments 19(e)(3)(iii)-2, -3).

Special cases:

- Shopping permitted but no written list given: the charge is in the 10 percent group, not the no limit class. If the provider is the creditor or its affiliate, it is zero tolerance (comment 19(e)(3)(iii)-2).
- "Paid to": a fee that the creditor passes to another party is not paid to the creditor (comment 19(e)(3)(i)-3).
- Amount to compare: the "final amount for the charge paid by or imposed on the consumer at consummation or settlement, whichever is later" (comment 19(e)(3)(i)-2).
- Unrounded numbers: "the creditor should use unrounded numbers to compare the actual charge ... with the estimated cost" (comment 19(e)(3)(i)-7). Store the unrounded estimate with the rounded disclosed amount.

### 3.2 How to sum and compare the 10 percent group

- Test, (e)(3)(ii)(A): the aggregate paid "does not exceed the aggregate amount of such charges disclosed ... by more than 10 percent".
- Only the sum matters. One charge may increase by more than 10 percent (comment 19(e)(3)(ii)-2.i).
- A charge that was not on the estimate is added to the actual sum (comment 19(e)(3)(ii)-2.ii).
- The estimated sum "must reflect charges for services that are actually performed". Remove the estimate of a service that was not obtained (comment 19(e)(3)(ii)-5).
- A charge moves out of the group if the consumer chooses a provider that is not on the list. Then (e)(3)(iii)(D) applies (comment 19(e)(3)(ii)-3). The author of this note reads this to mean: remove both the estimate and the actual amount of that charge from the group.

### 3.3 How to compute the excess

The method below follows comment 19(f)(2)(v)-1 and comment 38(h)(3)-2.i ("calculate subtotals for each type of excess amount, and then add such subtotals together").

1. Zero tolerance: for each charge, excess = actual minus baseline, if positive. Add the positive amounts. The rule is written for each charge. The author reads this as: a decrease in one charge does not offset an increase in another charge.
2. Lender credits: excess = estimated total lender credits minus actual total lender credits (specific plus non-specific), if positive. See comment 19(e)(3)(i)-6.
3. 10 percent group: excess = (sum of actual charges) minus 1.10 × (sum of baseline estimates), if positive.
4. Total excess = sum of 1, 2 and 3. This is the refund amount.

The baseline is the original estimate, or a valid revised estimate (3.4). The text gives no rounding rule for the excess or the refund.

### 3.4 Revised estimates that reset the baseline, (e)(3)(iv)

A creditor "may use a revised estimate of a charge instead of the estimate of the charge originally disclosed" only for these reasons:

| Cite | Reason | Decisive text or condition |
| --- | --- | --- |
| (A) | Changed circumstance affecting settlement charges | The change causes a charge to increase or, for the 10 percent group, causes "the aggregate amount of such charges to increase by more than 10 percent". A changed circumstance is: (1) an extraordinary event beyond control or other unexpected event specific to the consumer or transaction; (2) information the creditor relied on that "was inaccurate or changed after the disclosures were provided"; (3) new information the creditor did not rely on |
| (B) | Changed circumstance affecting eligibility | The consumer is ineligible for an estimated charge because a changed circumstance affected creditworthiness or the value of the security |
| (C) | Revisions requested by the consumer | "The consumer requests revisions to the credit terms or the settlement that cause an estimated charge to increase." |
| (D) | Interest rate dependent charges | "The points or lender credits change because the interest rate was not locked". The creditor must provide a revised estimate "No later than three business days after the date the interest rate is locked" |
| (E) | Expiration | The consumer indicates intent to proceed "more than 10 business days" after the estimate was provided, or after a longer period that the creditor set. No other reason is needed (comment 19(e)(3)(iv)(E)-1) |
| (F) | Delayed settlement on a construction loan | New construction, settlement expected more than 60 days after the estimate, and the original estimate states that the creditor may issue revised disclosures "at any time prior to 60 days before consummation". Without the statement, no reset for this reason |

Limits on a reset:

- Only "to the extent that the reason for revision ... actually increased the particular charge" (comment 19(e)(3)(iv)-2). Charges that the reason did not change keep their old baseline, even if the revised form shows new amounts (comment 19(e)(3)(iv)-5).
- 10 percent group: if the changed circumstance does not raise the group sum by more than 10 percent, the baseline stays at the original estimates (comment 19(e)(3)(iv)(A)-1.ii). Increases from separate changed circumstances add together. A 5 percent increase and a later 6 percent increase make 11 percent and permit the reset (comment 19(e)(4)(i)-1.ii).
- The six application items are presumed collected. Their later receipt is not a changed circumstance (comment 19(e)(3)(iv)(A)-3).
- A revised estimate for information only is permitted, but it does not reset the baseline (comment 19(e)(3)(iv)-4).
- Records must show the original estimate, the reason, its effect on the cost, and the timing (comment 19(e)(3)(iv)-3).

## 4. Timing of revised estimates and the refund

| Cite | Rule |
| --- | --- |
| (e)(4)(i) | The creditor provides the revised estimate "within three business days of receiving information sufficient to establish that one of the reasons for revision ... applies." General business day. The revised amounts may also be given on the Closing Disclosure |
| (e)(4)(ii) | No revised Loan Estimate "on or after the date on which the creditor provides" the Closing Disclosure |
| (e)(4)(ii) | "The consumer must receive any revised version ... not later than four business days prior to consummation." Specific business day |
| (e)(4)(ii) | If not given in person, the consumer is considered to receive it "three business days after the creditor delivers or places such version in the mail." Specific business day. This also applies to email (comment 19(e)(1)(iv)-2). Evidence of earlier receipt may be used |
| (e)(3)(iv)(D) | Rate lock: revised estimate no later than three business days after the lock date. If the lock occurs on or after the Closing Disclosure date, use a corrected Closing Disclosure (comment 19(e)(3)(iv)(D)-2) |
| (f)(2)(v) | "If amounts paid by the consumer exceed the amounts specified under paragraph (e)(3)(i) or (ii) of this section, the creditor complies with paragraph (e)(1)(i) of this section if the creditor refunds the excess to the consumer no later than 60 days after consummation". The creditor must also deliver or mail corrected disclosures that show the refund "no later than 60 days after consummation" |

The timing of the first estimate is in the "Timing" row of section 2. Receipt of the first estimate follows the same three-business-day rule, (e)(1)(iv).

## 5. Amendments in 2024, 2025 and 2026

- 12 CFR 1026.19: no amendment. The eCFR history shows the last change on 2018-06-01 (83 FR 19174). The comments to section 19 are identical in the 2023-12-21 and 2026-12-07 versions.
- 12 CFR 1026.37: one amendment. The PACE financing rule (90 FR 2434, published 2025-01-10, effective 2026-03-01) added a new paragraph (p), "PACE transactions", and comments 37(p)(5)-1 and 37(p)(7)(ii)-1. Paragraph (p) changes the content only for PACE transactions as defined in 1026.43(b)(15). Paragraphs (a) through (o) are identical in the 2023-12-21 and 2026-12-07 versions. The other comments to section 37 are also identical.
- The Federal Register search returned 17 final rules for part 1026 from 2024-01-01 to 2026-12-09. Judged by title only, none of the others changes 1026.19(e), 1026.19(f) or 1026.37. Their texts were not read.
- The eCFR text of 1026.19 and 1026.37 shows no pending amendment notice on 2026-12-07.

## 6. Test cases that follow from the text

Each case gives inputs and the expected result. "Official" means the numbers are from the official interpretation. "Derived" means the author of this note calculated the case from the text.

| # | Cite | Inputs | Expected result | Origin |
| --- | --- | --- | --- | --- |
| 1 | Comment 19(f)(2)(v)-1 | Four zero tolerance charges exceed their estimates by $30, $25, $25, $15. 10 percent group: estimated sum $1,000, actual sum $1,190 | Zero tolerance excess $95. Group limit $1,100, group excess $90. Refund $185, due no later than 60 days after consummation | Official |
| 2 | Comment 19(e)(3)(ii)-2.i | 10 percent group estimated sum $1,000, with a settlement agent fee of $300. Actual: settlement agent fee $380, other charges $700 | Actual sum $1,080 does not exceed $1,100. Excess $0, although one fee increased by more than 10 percent | Official limits ($330, $1,100). Actual amounts derived |
| 3 | Comment 19(e)(3)(ii)-2.ii | Group estimated sum $1,000. No notary fee on the estimate. A $10 notary fee is charged. Other actual charges $1,000 | Actual sum $1,010 does not exceed $1,100. Excess $0 | Official limit. Actual sum derived |
| 4 | Comment 19(e)(3)(ii)-5 | Group estimated sum $1,000 includes a $100 pest inspection that was not obtained. Actual sum $1,000 | Baseline $900. Limit $990. Excess $10 | Official rule (subtract $100). Result derived |
| 5 | (e)(3)(ii)(A) | Group baseline $1,000. Actual sum exactly $1,100.00. Then actual sum $1,100.01 | First: excess $0 (not "more than 10 percent"). Second: excess $0.01 | Derived |
| 6 | Comment 19(e)(3)(i)-5 | Lender credits estimated $750. Actual lender credits $500 | Increased charge. Excess $250 | Official facts. Amount derived |
| 7 | Comment 19(e)(3)(i)-5 | Lender credit $750 to cover a $750 appraisal fee. Fee falls by $50 and the creditor reduces the credit to $700 | Violation of (e)(3)(i). Excess $50 | Official facts. Amount derived |
| 8 | Comment 19(e)(3)(iv)(A)-1.i | Appraisal fee to an affiliate. Estimate $200. Changed circumstance raises the fee to $400. Actual $400 | With a timely revised estimate: baseline $400, excess $0. Without it: baseline $200, excess $200 | Official facts. $200 excess derived |
| 9 | Comment 19(e)(3)(iv)(A)-1.ii | Title fees in the group. Estimate $400, actual $500. The changed circumstance raises the group sum by only 5 percent. A revised estimate shows $500 | No reset. Compare the actual $500 with the original $400 inside the group sum | Official |
| 10 | Comment 19(e)(4)(i)-1.ii | Group: an earlier changed circumstance added 5 percent. On Monday, new information adds 6 percent | Total 11 percent. Reset is permitted. Revised estimate due by Thursday | Official |
| 11 | Comment 19(e)(3)(i)-2 | Consumer pays $100 for recording fees at consummation. Actual fees $70. Creditor refunds $30 after recording | The charge paid is $70 | Official |
| 12 | Comment 19(e)(1)(iii)-2 | Loan Estimate delivered or mailed Monday, June 1 | Earliest consummation Tuesday, June 9. Saturday is a business day for this count | Official |
| 13 | Comment 37(o)(4)(i)(A)-1 | Periodic mortgage insurance $164.50. Then $164.49. Per-diem interest $68.1254 | "$165". Then "$164". Per diem "$68.13" or "$68.12" | Official |
| 14 | Comment 37(o)(4)(i)(C)-1 | Principal and interest $2,000.49. Mortgage insurance $164.49. No escrow | Add $2,000.49 and the rounded $164. Round $2,164.49. Disclose "$2,164" | Official |
| 15 | Comments 37(o)(4)(ii)-1 and 37(o)(4)(i)(B)-1 | Rates 2.4999, 7.005, 7.000 percent. Loan amounts $481,516.23 and $481,516.00 | "2.5%", "7.005%", "7%". "$481,516.23" and "$481,516" | Official |
