# Closing Disclosure content, comparison with the Loan Estimate, and HMDA cost fields

**Purpose.** This note gives coding agents the rule text they need to specify, calculate and test the structured content of the Closing Disclosure (CD) for closed-end consumer credit secured by real property (fixed and adjustable rate, purchase and refinance, no reverse mortgages). It covers the content items of 12 CFR 1026.38, the comparison of the CD with the last Loan Estimate (LE), the accuracy tolerances, the rules for corrected disclosures, and the HMDA data points that read CD amounts. It does not cover the page layout of form H-25. It is not legal advice.

**Date read:** 2026-12-09. The eCFR reported title 12 as "up to date as of 2026-12-07".

## Sources

| Section | URL |
| --- | --- |
| 12 CFR 1026.38 (CD content) | <https://www.ecfr.gov/current/title-12/section-1026.38> |
| 12 CFR 1026.37 (LE content) | <https://www.ecfr.gov/current/title-12/section-1026.37> |
| 12 CFR 1026.19(e), (f) | <https://www.ecfr.gov/current/title-12/section-1026.19> |
| 12 CFR 1026.22 (APR accuracy) | <https://www.ecfr.gov/current/title-12/section-1026.22> |
| 12 CFR 1026.2(a)(6), 1026.4(a), 1026.18(b), 1026.32(b)(6) | <https://www.ecfr.gov/current/title-12/part-1026> |
| Supplement I to Part 1026 (official interpretations) | <https://www.ecfr.gov/current/title-12/part-1026/appendix-Supplement%20I%20to%20Part%201026> |
| 12 CFR 1024.17(c), (d) (Regulation X escrow) | <https://www.ecfr.gov/current/title-12/section-1024.17> |
| 12 CFR 1003.4(a)(17) to (22) | <https://www.ecfr.gov/current/title-12/section-1003.4> |
| Supplement I to Part 1003 | <https://www.ecfr.gov/current/title-12/part-1003/appendix-Supplement%20I%20to%20Part%201003> |
| 90 FR 2434 (PACE final rule) | <https://www.federalregister.gov/documents/2025/01/10/2024-30628/residential-property-assessed-clean-energy-financing-regulation-z> |
| CFPB interactive regulation, 1026.38 (cross-check only) | <https://www.consumerfinance.gov/rules-policy/regulations/1026/38/> |

The text came from the eCFR versioner API (`www.ecfr.gov/api/versioner/v1/full/2026-12-07/title-12.xml`). No official host refused automated reading. law.cornell.edu was not used. "Comment 38(i)-2" means comment 2 to 1026.38(i) in Supplement I.

**NOT VERIFIED (not read):** appendix H (form H-25 and its section letters; the letters K and L below come from comments only); appendix J (APR method); comment 17(c)(1)-10 (rate assumptions for adjustable-rate calculations); 1026.4(b) to (f) (which charges are finance charges); the commentary to 1026.19(e)(3) (how to compute tolerance excesses); most of the commentary to 1026.37 and to 1026.38(j) and (k); the FFIEC HMDA filing instructions (field formats and codes); proposed rules.

## 1. Content of the Closing Disclosure: 12 CFR 1026.38(a) to (t)

General rules:

- The CD must "reflect the actual terms of the legal obligation" and the actual settlement costs. Estimates are allowed only when the actual amount is unknown (comment 38-3).
- An item that does not apply stays blank. The form "may not be modified to state 'not applicable' or 'N/A'" (comment 38-1).
- Dollar amounts are exact, with cents, unless 1026.38(t)(4) requires rounding (comment 38(t)(4)-1).
- Each cost in (f) and (g) is designated borrower-paid at closing, borrower-paid before closing, seller-paid at closing, seller-paid before closing, or paid by others.

| Cite | Item | Data needed | Calculation or rounding | Applies |
| --- | --- | --- | --- | --- |
| (a)(1), (2) | Form title; purpose statement | Fixed text | None | Always |
| (a)(3)(i), (ii) | Date Issued; Closing Date | Date the CD is delivered to the consumer; date of consummation | None | Always |
| (a)(3)(iii) | Disbursement Date | Purchase: date the cash to close or cash to seller is expected to be paid. Other: date some or all of the loan amount is expected to be paid to the consumer or a third party other than a settlement agent | None | Always |
| (a)(3)(iv) to (vi) | Settlement Agent; File #; Property | Agent name; agent file number; property address | None | Always |
| (a)(3)(vii) | Sale Price, or Appraised Prop. Value | Contract sale price (seller). Appraised value (no seller). Label "Estimated Prop. Value" if no appraisal (comment 38(a)(3)(vii)-1) | None | Always |
| (a)(4) | Borrower; Seller; Lender | Names; mailing address of borrower and seller | None | Seller where applicable |
| (a)(5)(i) to (v) | Loan Term; Purpose; Product; Loan Type; Loan ID # | As 1026.37(a)(8) to (12). Purpose: Purchase, Refinance, Construction, Home Equity Loan. Product: Adjustable Rate, Step Rate or Fixed Rate, preceded by the first applicable feature (Negative Amortization, Interest Only, Step Payment, Balloon Payment, Seasonal Payment). Loan Type: Conventional, FHA, VA, Other | None | Always |
| (a)(5)(vi) | MIC # | Case number of any mortgage insurance policy | None | "if required by the creditor" |
| (b) | Loan Terms | As 1026.37(b): loan amount, interest rate, periodic principal and interest, prepayment penalty (yes/no, maximum amount, year the penalty period ends), balloon payment (yes/no, maximum amount, due year); for the first three, "Can this amount increase after closing?" with details | Loan amount unrounded; no decimals if whole ((t)(4)(iii)). Rate: (t)(4)(ii). Principal and interest shows cents. Amounts under 1026.37(b)(6) and (7) round to the nearest dollar | Always |
| (c) | Projected Payments | As 1026.37(c)(1) to (4), except (c)(4)(vi): up to four payment periods, each with principal and interest, mortgage insurance, escrow and total; then taxes, insurance and assessments; a reference to (l)(7) | Escrow amount: from the Regulation X escrow analysis (12 CFR 1024.17) if the loan is subject to RESPA; otherwise that analysis or the 1026.37(c)(5) method. Rounding as on the LE | Always |
| (d)(1) | Costs at Closing | Closing Costs with Loan Costs, Other Costs, Lender Credits; Cash to Close | Closing Costs = (f)(4) + (g)(5) + (h)(3). Cash to Close = (i)(9)(ii) | Standard table |
| (d)(2) | Cash to Close, alternative | Amount from (e)(5)(ii); from or to the consumer | None | Alternative table |
| (e) | Alternative Calculating Cash to Close | See section 2 | See section 2 | Alternative table |
| (f)(1) | Origination Charges | Each charge in 1026.37(f)(1); points as a percentage of the loan amount and a dollar amount; creditor-paid compensation to a third-party loan originator, with the originator's name | Total = sum of items borrower-paid at or before closing | Always |
| (f)(2) | Services Borrower Did Not Shop For | Each required service the consumer did not shop for; payee name | Total borrower-paid. Includes a shoppable service when the consumer chose a provider on the creditor's written list | Always |
| (f)(3) | Services Borrower Did Shop For | Each required service the consumer shopped for; payee name | Total borrower-paid. Includes a shoppable service when the consumer chose a provider not on the list | Always |
| (f)(5), (f)(4) | Loan Costs Subtotals; Total Loan Costs (Borrower-Paid) | None new | (f)(5) = (f)(1) + (f)(2) + (f)(3), borrower-paid at or before closing. (f)(4) = sum of the borrower-paid amounts in (f)(5) | Always |
| (g)(1) | Taxes and Other Government Fees | Recording fees (deed and security instrument amounts shown separately); each transfer tax with the government entity | Total borrower-paid | Always |
| (g)(2) | Prepaids | As 1026.37(g)(2): homeowner's insurance premium (months), mortgage insurance premium (months), prepaid interest (amount per day, days, rate), property taxes (months); payee | Prepaid interest uses the rate in (b). A negative result is disclosed as negative. Disclose $0.00 if none (comments 38(g)(2)-2 to -4) | Always |
| (g)(3) | Initial Escrow Payment at Closing | See section 4 | See section 4 | Escrow account |
| (g)(4) | Other | Other charges for services required or obtained in the real estate closing; payee | Title insurance items start with "Title -". Separate insurance, warranty, guarantee or event-coverage premiums end with "(optional)" | Always |
| (g)(6), (g)(5) | Other Costs Subtotals; Total Other Costs (Borrower-Paid) | None new | (g)(6) = (g)(1) to (g)(4), borrower-paid at or before closing. (g)(5) = sum of the borrower-paid amounts in (g)(6) | Always |
| (h)(2) | Closing Costs Subtotals | None new | (f)(5) + (g)(6) for borrower-paid; also totals of the seller-paid and paid-by-others columns | Always |
| (h)(3) | Lender Credits | General credit from the creditor; amount of any tolerance refund in it | "as a negative number", borrower-paid at closing. A credit for a specific charge goes in the paid-by-others column of that charge instead (comment 38(h)(3)-1) | Always |
| (h)(1) | Total Closing Costs (Borrower-Paid) | None new | Borrower-paid (h)(2) + (h)(3) | Always |
| (h)(4) | Labels and order | LE label and LE order of each cost | Same terminology and sequence as the LE | Always |
| (i) | Calculating Cash to Close | See section 2 | See section 2 | Standard table |
| (j) | Summary of borrower's transaction | (j)(1): amounts due from borrower (sale price, personal property, closing costs paid at closing, adjustments). (j)(2): amounts already paid (deposit, loan amount, loans assumed, seller credit, other credits, adjustments) | Cash to Close = (j)(1)(i) minus (j)(2)(i). Positive: due from the consumer. Negative: due to the consumer (comment 38(j)(3)(iii)-2). Items marked "P.O.C." stay out of the totals | Standard table |
| (k) | Summary of seller's transaction | Amounts due to and due from the seller | Cash = (k)(1)(i) minus (k)(2)(i) | Seller |
| (l)(1) to (6) | Assumption; Demand Feature; Late Payment; Negative Amortization; Partial Payments; Security Interest | Yes/no facts from the legal obligation; late charge and days; partial payment policy; property address with zip code | None | Always |
| (l)(7) | Escrow Account | See section 4 | See section 4 | Always |
| (m) | Adjustable Payment (AP) Table | As 1026.37(i) | Dollar amounts round to the nearest dollar | Only if principal and interest may change for a reason other than a rate change, or the product is Seasonal Payment. Otherwise "this table is not permitted" (comment 38(m)-3) |
| (n) | Adjustable Interest Rate (AIR) Table | As 1026.37(j): index and margin, initial rate, minimum and maximum rate, change frequency, limits on changes | Percentages: (t)(4)(ii) | Only if the rate may change after consummation (comment 38(n)-3) |
| (o) | Loan Calculations | See section 3 | See section 3 | Always |
| (p) | Other Disclosures | Appraisal; Contract Details; Liability after Foreclosure (State law); Refinance; Tax Deductions | Fixed statements | Appraisal only if 15 U.S.C. 1639h or 1691(e) applies |
| (q), (r), (s) | Questions notice; Contact Information; signature statement | For lender, mortgage broker, real estate brokers and settlement agent: name, address, NMLS ID or State license ID, contact person, contact ID, email, phone | None | Each party that takes part |
| (t) | Form and rounding | (t)(1): only the required information, in the form's order. (t)(3): form H-25 is mandatory for a federally related mortgage loan; otherwise "substantially similar" | See below | Always |

Rounding rules, 1026.38(t)(4):

- Percentages in (b), (f)(1), (n), (o)(4) and (o)(5): "rounding the exact amounts to three decimal places and then dropping any trailing zeros to the right of the decimal point".
- The "Loan Estimate" column of the tables in (e) and (i) rounds to the nearest whole dollar ((t)(4)(i)(C)).
- Half rounds up: $164.50 becomes $165 and $164.49 becomes $164 (comment 37(o)(4)(i)(A)-1).

Paragraph (u) (PACE transactions) is out of scope (section 7).

## 2. Calculating cash to close: 1026.38(i) and 1026.38(e)

### 2.1 Rules for both tables

- Each row has the columns "Loan Estimate", "Final" and "Did this change?".
- The "Loan Estimate" column holds the amounts "disclosed on the most recent Loan Estimate provided to the consumer" (comments 38(i)-5 and 38(e)-6), rounded to the nearest dollar.
- The "Final" column shows two decimal places (comment 38(i)-2).
- The change test does not use the rounded LE amount. It is "based on the actual, non-rounded estimate that would have been disclosed on the Loan Estimate" (comments 38(i)-2 and 38(e)-3). The system must keep the unrounded LE amounts.
- If the amounts differ ("unless the difference is due to rounding"), the answer is "YES" with the row's statement. If they are equal, the answer is "NO", with no narrative text (comment 38(i)-1).
- The rule does not say how to choose "increased" or "decreased" for a negative amount. Author's reading: compare the size of the payment or credit, not the signed number.

### 2.2 Standard table, 1026.38(i)

| Row | Loan Estimate column | Final column | Sign of Final | Statement when changed |
| --- | --- | --- | --- | --- |
| (i)(1) Total Closing Costs | 1026.37(h)(1)(i) | (h)(1) | Positive | See 2.3 |
| (i)(2) Closing Costs Paid Before Closing | Always $0 | Borrower-paid before closing part of (h)(2) | Negative | The consumer paid these amounts before consummation |
| (i)(3) Closing Costs Financed (Paid from your Loan Amount) | 1026.37(h)(1)(ii) | Closing costs paid from loan proceeds | Negative or $0 | The consumer included the closing costs in the loan amount, which increased the loan amount |
| (i)(4) Down Payment/Funds from Borrower | 1026.37(h)(1)(iii) | See below | Positive or $0 | "You increased this payment" or "decreased"; see the details in (j)(1) or (j)(2) (Section K or L) |
| (i)(5) Deposit | 1026.37(h)(1)(iv) | (j)(2)(ii) | Negative | Increased or decreased; see (j)(2)(ii) |
| (i)(6) Funds for Borrower | 1026.37(h)(1)(v) | See below | Negative or $0 | "This amount increased" or "decreased" |
| (i)(7) Seller Credits | 1026.37(h)(1)(vi) | (j)(2)(v) | Negative | See (j)(2)(v), the seller-paid column, or both |
| (i)(8) Adjustments and Other Credits | 1026.37(h)(1)(vii) | See below | Either | See the details in (j)(1) and (j)(2) |
| (i)(9) Cash to Close | 1026.37(h)(1)(viii) | Sum of the Final amounts of (i)(1) to (i)(8) | Either | None required |

Calculations:

- **(i)(3)** (comment 38(i)(3)-1). Subtract "the total amount of payments to third parties not otherwise disclosed under § 1026.38(f) and (g)" from the loan amount. These payments include the sale price, construction costs and payoffs of debt. If the result is zero or negative, disclose $0. If positive, disclose it as a negative number, "but only to the extent that the absolute value ... does not exceed the total amount of closing costs disclosed under § 1026.38(h)(1)".
- **(i)(4), simple purchase** ((i)(4)(ii)(A)(1)). Sale price minus the sum of the loan amount and existing loans assumed ((j)(2)(iv)). Funds for Borrower is then $0 (comment 38(i)(6)(ii)-2).
- **(i)(4) and (i)(6), all other transactions** ((i)(6)(iv)). This covers a refinance, a purchase with simultaneous subordinate financing or improvements, and a purchase where the loan amount plus assumed loans exceeds the sale price. Compute X = (existing debt satisfied, disclosed under (j)(1)(ii), (iii) and (v)) minus (loan amount + assumed loans, "excluding any closing costs financed disclosed under paragraph (i)(3)(ii)"). If X is positive, Down Payment/Funds from Borrower = X and Funds for Borrower = $0. If X is negative, Funds for Borrower = X and the other row = $0. If X is zero, both are $0. Author's reading of "excluding": subtract the absolute value of closing costs financed from the loan amount.
- **(i)(8)** Total of (j)(1)(iii) and (v) (only amounts not already used in (i)(4) or (i)(6)), plus (j)(1)(vi) to (x), minus the total of (j)(2)(vi) to (xi).
- **(i)(9)** The Final amount "is the same as the amount disclosed ... as 'Cash to Close' under § 1026.38(j)(3)(iii)" (comment 38(i)(9)(ii)-1). A negative result is disclosed as a negative number.

### 2.3 Statements for a change in Total Closing Costs, (i)(1)(iii)(A) and (e)(2)(iii)(A)

1. A statement that the amount changed.
2. A reference to Total Loan Costs (f)(4), to Total Other Costs (g)(5), or to both. Refer only to the subtotal that contains the changed charges (comment 38(i)(1)(iii)(A)-1).
3. If the increase exceeds the limits of 1026.19(e)(3): "a statement that such increase exceeds the legal limits by the dollar amount of the excess". If a refund is given, add a reference to Lender Credits (h)(3) or to the principal reduction ((j)(1)(v) on the standard form; (t)(5)(vii)(B) on the alternative form).

The excess "shall equal the sum total of all excesses" under 1026.19(e)(3)(i) and (ii). Compute the excess for each category, then add (comment 38(i)(1)(iii)(A)-2):

- 1026.19(e)(3)(i): a charge is in good faith if it "does not exceed the amount originally disclosed". Each charge is tested alone.
- 1026.19(e)(3)(ii): recording fees and third-party services the consumer may shop for (not paid to the creditor or an affiliate) are tested as one aggregate. The aggregate may not exceed the estimate "by more than 10 percent".
- 1026.19(e)(3)(iii): no limit for prepaid interest, property insurance premiums, escrow deposits, services from a provider the consumer chose off the list, and services the creditor does not require.
- An estimated service that was not performed is left out (comment 38(i)(1)(iii)(A)-2.ii).

### 2.4 Alternative table, 1026.38(e)

Use: only for a transaction without a seller or for simultaneous subordinate financing. Use is required if the LE used the optional table of 1026.37(h)(2). It goes with the alternative Costs at Closing of (d)(2) (comment 38(e)-1). The form then has a "Payoffs and Payments" table and may drop the tables of (j) and (k) ((t)(5)(vii)).

| Row | Loan Estimate column | Final column | Statement when changed |
| --- | --- | --- | --- |
| (e)(1) Loan Amount | 1026.37(b)(1) | Loan amount in (b) | "This amount increased" or "decreased" |
| (e)(2) Total Closing Costs | 1026.37(h)(2)(ii) | (h)(1) with the sign reversed (normally negative) | As in 2.3 |
| (e)(3) Closing Costs Paid Before Closing | Always $0 | Borrower-paid before closing part of (h)(2), "as a positive number" | The consumer paid these amounts before consummation |
| (e)(4) Total Payoffs and Payments | 1026.37(h)(2)(iii) | Total of the Payoffs and Payments table with the sign reversed | Reference to that table |
| (e)(5) Cash to Close | 1026.37(h)(2)(iv), with from or to | Sum of the Final amounts of (e)(1) to (e)(4), "disclosed as a positive number", with a statement of from or to the consumer | None required |
| (e)(6) Closing Costs Financed | None | (e)(1)(ii) + (e)(4)(ii), "only to the extent that the sum is greater than zero and less than or equal to" (h)(1) minus the borrower-paid before closing part of (h)(2) | None |

Author's reading for (e)(5): a positive sum means cash to the consumer. A negative sum means cash from the consumer.

## 3. Loan calculations and accuracy: 1026.38(o), 1026.22(a)

| Cite | Item | Definition | Accuracy rule |
| --- | --- | --- | --- |
| (o)(1) | Total of Payments | "the total the consumer will have paid after making all payments of principal, interest, mortgage insurance, and loan costs, as scheduled", through the end of the loan term. Exclude charges designated seller-paid or paid by others. A specific credit reduces the total. A general credit does not (comment 38(o)(1)-1) | Accurate if "understated by no more than $100" or "greater than the amount required to be disclosed" |
| (o)(2) | Finance Charge | Calculated under 1026.4. "The finance charge is the cost of consumer credit as a dollar amount" (1026.4(a)). One total; no itemization | Same two tests. They also cover the "other disclosures affected by the disclosed financed charge (including the amount financed and the annual percentage rate)" |
| (o)(3) | Amount Financed | Per 1026.18(b): principal loan amount, plus other amounts financed by the creditor that are not part of the finance charge, minus any prepaid finance charge | Follows the finance charge tolerance |
| (o)(4) | Annual Percentage Rate | Per 1026.22 and appendix J (actuarial method or United States Rule) | 1026.22(a), below |
| (o)(5) | Total Interest Percentage | "The total amount of interest that the consumer will pay over the life of the loan, expressed as a percentage of the amount of credit extended" (1026.37(l)(3)). Assume full, on-time payments. Include prepaid interest; negative prepaid interest counts as negative (comment 37(l)(3)-1). Adjustable rate: per comment 17(c)(1)-10 (NOT VERIFIED) | None stated in 1026.38(o) |

Dollar amounts in (o) are exact. Percentages follow (t)(4)(ii).

APR accuracy, 1026.22(a):

- (a)(2), regular transaction: accurate if "not more than 1/8 of 1 percentage point above or below" the APR determined under (a)(1).
- (a)(3), irregular transaction: 1/4 of 1 percentage point. Irregular means "multiple advances, irregular payment periods, or irregular payment amounts (other than an irregular first period or an irregular first or final payment)". The comment gives payments that "vary to reflect the consumer's seasonal income" as an example. A variable-rate loan disclosed on a regular amortization schedule is not irregular (comment 22(a)(3)-1).
- (a)(4), mortgage loans: the APR is also accurate if "the rate results from the disclosed finance charge" and that finance charge is accurate under 1026.38(o)(2).
- (a)(5), mortgage loans: if the finance charge is wrong but within tolerance, a disclosed APR is also accurate when it errs in the same direction and is closer to the actual APR than the (a)(4) rate.

## 4. Escrow: 1026.38(g)(3) and 1026.38(l)(7)

**Initial escrow payment at closing, (g)(3).** Itemize each periodic charge placed into the escrow account at consummation, with "a relevant label, monthly payment amount, and number of months collected at closing" (comment 38(g)(3)-1). The prescribed lines are homeowner's insurance, mortgage insurance and property taxes (1026.37(g)(3)). The last line is "the applicable aggregate adjustment pursuant to 12 CFR 1024.17(d)(2)", labeled "aggregate adjustment". Then give the total borrower-paid. Regulation X, 12 CFR 1024.17(d)(2), describes the aggregate analysis: project the monthly balance for the next year with monthly deposits of one-twelfth of the annual disbursements; add the amount that brings the lowest balance to zero; add the cushion. The cushion is at most one-sixth of the estimated total annual disbursements (1024.17(c)).

**Escrow account section, (l)(7).**

| Cite | Item | Rule | Applies |
| --- | --- | --- | --- |
| (l)(7)(i) | Statement whether an escrow account is or will be established | Fixed statements | Always |
| (l)(7)(i)(A)(4) | Monthly Escrow Payment | Amount paid into escrow with each periodic payment in the first year. Equals the escrow payment in (c)(1) plus any mortgage insurance premium paid through escrow (comment 38(l)(7)(i)(A)(4)-1) | Escrow account |
| (l)(7)(i)(A)(1) | Escrowed Property Costs over Year 1 | Monthly Escrow Payment "multiplied by the number of periodic payments scheduled to be made to the escrow account during the first year after consummation"; name each charge. The count can be less than 12 | Escrow account |
| (l)(7)(i)(A)(2) | Non-Escrowed Property Costs over Year 1 | Estimate of first-year property costs (1026.43(b)(8)) known to the creditor and not paid from escrow; name each charge | Escrow account |
| (l)(7)(i)(A)(3) | Initial Escrow Payment | The total from (g)(3) | Escrow account |
| (l)(7)(i)(A)(5) | Safe harbor | The creditor complies with (A)(1) and (A)(4) if it uses amounts from the Regulation X escrow analysis | Escrow account |
| (l)(7)(i)(B)(1) | Property Costs over Year 1 | Estimated first-year property costs the consumer pays directly | No escrow account |
| (l)(7)(i)(B)(2) | Escrow Waiver Fee | Fee for not establishing an escrow account; also the reason for no account | No escrow account |
| (l)(7)(ii) | "In the future" statements | Fixed statements | Always |

## 5. Timing and changes after the Closing Disclosure: 1026.19(f)

Base rule, (f)(1)(ii)(A): the consumer must receive the CD "no later than three business days before consummation". Here a business day is every calendar day "except Sundays and the legal public holidays specified in 5 U.S.C. 6103(a)" (1026.2(a)(6)). If the CD is not given in person, the consumer is "considered to have received the disclosures three business days after they are delivered or placed in the mail" ((f)(1)(iii)). Email follows the same rule. The creditor may instead rely on evidence of earlier receipt (comments 19(f)(1)(iii)-1 and -2). The consumer may waive the wait only for a bona fide personal financial emergency, with a dated written statement ((f)(1)(iv)).

| Cite | Trigger | Required action | New 3-business-day wait |
| --- | --- | --- | --- |
| (f)(2)(ii)(A) | The disclosed APR "becomes inaccurate, as defined in § 1026.22" | Corrected CD with all changed terms, received 3 business days before consummation | Yes |
| (f)(2)(ii)(B) | "The loan product is changed", so the Product disclosure is inaccurate | Same | Yes |
| (f)(2)(ii)(C) | "A prepayment penalty is added" | Same | Yes |
| (f)(2)(i) | Any other inaccuracy before consummation | Corrected CD received "at or before consummation". Also permit the consumer to inspect the CD "during the business day immediately preceding consummation" | No |
| (f)(2)(iii) | An event "in connection with the settlement" during the 30 days after consummation changes an amount actually paid by the consumer | Deliver or mail a corrected CD "not later than 30 days after receiving information sufficient to establish that such event has occurred" | Not applicable |
| (f)(2)(iv) | "non-numeric clerical errors" | Deliver or mail a corrected CD "no later than 60 days after consummation" | Not applicable |
| (f)(2)(v) | Amounts paid exceed the limits of 1026.19(e)(3)(i) or (ii) | Refund the excess and deliver or mail a corrected CD that shows the refund, both "no later than 60 days after consummation" | Not applicable |

Details:

- Only the three (f)(2)(ii) triggers restart the wait. Removal of a prepayment penalty does not, because (C) "applies only when a prepayment penalty is added" (comment 19(f)(2)(ii)-1.iii). Each later product change restarts the wait again.
- Author's reading: an APR that falls because the finance charge fell is still accurate under 1026.22(a)(4), because an overstated finance charge is accurate under 1026.38(o)(2)(ii). It then needs only an (f)(2)(i) correction.
- Per-diem interest: no corrected CD is required after consummation if the only changes are to per-diem interest and the disclosures it affects (comment 19(f)(2)(iii)-2).
- Clerical error: one that "does not affect a numerical disclosure and does not affect requirements imposed by § 1026.19(e) or (f)". A wrong payee name is clerical. A wrong property address is not (comment 19(f)(2)(iv)-1).
- A refund appears as a lender credit in (h)(3) with a statement, or as a principal reduction (comments 38(h)(3)-2 and 38-4).

## 6. HMDA data points that read the Closing Disclosure: 12 CFR 1003.4(a)

| Regulation C cite | Data point | CD amount it reads | Reported when |
| --- | --- | --- | --- |
| 1003.4(a)(17)(i) | Total loan costs | "the amount of total loan costs, as disclosed pursuant to Regulation Z, 12 CFR 1026.38(f)(4)": Total Loan Costs (Borrower-Paid) | Loan subject to 1026.43(c) and a CD is provided |
| 1003.4(a)(17)(ii) | Total points and fees | Not on the CD. Calculated under 1026.32(b)(1) | Loan subject to 1026.43(c) but not to 1026.19(f). Not in scope here |
| 1003.4(a)(18) | Origination charges | "the total of all itemized amounts that are designated borrower-paid at or before closing, as disclosed pursuant to ... 1026.38(f)(1)" | Loan subject to 1026.19(f) |
| 1003.4(a)(19) | Discount points | "the points paid to the creditor to reduce the interest rate, expressed in dollars": the points line in (f)(1) | Loan subject to 1026.19(f) |
| 1003.4(a)(20) | Lender credits | "the amount of lender credits, as disclosed pursuant to ... 1026.38(h)(3)" | Loan subject to 1026.19(f) |
| 1003.4(a)(21) | Interest rate | With a CD, report "the interest rate disclosed pursuant to 12 CFR 1026.19(f)": the Interest Rate in Loan Terms, (b) (comment 4(a)(21)-1) | Covered loans and approved applications |
| 1003.4(a)(22) | Prepayment penalty term | "the term in months of any prepayment penalty, as defined in ... 1026.32(b)(6)(i)". Regulation C names no CD line | Loans subject to Regulation Z, except reverse mortgages and purchased loans |

Notes:

- Corrected disclosures, items (17) to (20): report the corrected amount if the corrected CD "was provided to the borrower prior to the end of the reporting period in which closing occurs". The date provided is the CD's Date Issued (comment 4(a)(17)(i)-3). Item (21) uses the same rule.
- When an item does not apply (for example an application without a CD), report that the requirement is not applicable.
- Item (20) reads only (h)(3). Author's reading: a credit for a specific charge, shown in the paid-by-others column, is not in this data point. The CD shows (h)(3) as a negative number. The sign for HMDA is NOT VERIFIED.
- Item (22): the CD shows the year in which the penalty period ends, counted from consummation (1026.37(b)(7)(i), (b)(8)(iii)). Author's reading: take the term in months from the loan terms, not from the CD year. No prepayment penalty means "not applicable" (comment 4(a)(22)-2).
- Item (21), adjustable rate with unknown rate: report the fully-indexed rate (comment 4(a)(21)-3).
- This note does not decide whether the lender is a HMDA reporter.

## 7. Amendments in 2024, 2025 and 2026

Method: the eCFR version history was listed for each section. The text in force on 2023-12-31 was compared line by line with the text in force on 2026-12-07.

| Text | Result |
| --- | --- |
| 1026.38 | Two changes. (1) Paragraph (u), PACE transactions, added by 90 FR 2434 (published 2025-01-10, effective 2026-03-01). (2) In the version dated 2024-07-08, punctuation only: the label in (e)(1) changed from "Loan Amount:" to "Loan Amount":. The Federal Register rule search returned no final rule for this change |
| 1026.37 | One change: paragraph (p), PACE transactions, same rule |
| Commentary to 1026.37 and 1026.38 | Only comments 37(p) and 38(u) added |
| 1026.19, 1026.22 and the commentary to 19(f) and 22 | No change |
| 1003.4 and comments 4(a)(17) to 4(a)(22) | No change |

Conclusion: no amendment in 2024, 2025 or 2026 changes paragraphs (a) to (t) of 1026.38, the (f)(2) rules, the tolerances or the HMDA mappings for loans in scope. A PACE transaction (1026.43(b)(15)) is out of scope. Other final rules for part 1026 in this period had titles about annual threshold adjustments and unrelated subjects. They were not read.

## 8. Test cases that follow from the text

**OI** = from the official interpretation. **Author** = derived by the author of this note.

1. **Rounding is not a change** (comment 38(i)-2; OI). LE column shows $12,500. Unrounded LE estimate is $12,500.35. Final total closing costs are $12,500.35. Expected: "Did this change?" = NO.
2. **Standard table, purchase** (1026.38(i); Author). Sale price $300,000.00. Loan amount $240,000.00. Borrower-paid closing costs $9,950.00, of which $450.00 before closing. Lender credit -$250.00. Deposit $10,000.00. Seller credit $2,000.00. Tax adjustment due from borrower $300.00. Expected Final column: Total Closing Costs 9,700.00; Paid Before Closing -450.00; Closing Costs Financed 0 (240,000 - 300,000 is negative); Down Payment 60,000.00; Deposit -10,000.00; Funds for Borrower 0; Seller Credits -2,000.00; Adjustments 300.00; Cash to Close 57,550.00. Cross-check with (j): due from borrower 300,000 + 9,250 + 300 = 309,550; already paid 10,000 + 240,000 + 2,000 = 252,000; difference 57,550.00, from the borrower.
3. **Standard table, refinance** ((i)(3), (i)(6)(iv); Author). Loan amount $200,000.00. Payoff of existing debt $180,000.00. Total closing costs $6,000.00, none paid before closing. Expected: Closing Costs Financed -6,000.00 (20,000 capped at 6,000). X = 180,000 - (200,000 - 6,000) = -14,000. Funds for Borrower -14,000.00; Down Payment/Funds from Borrower 0; Cash to Close 6,000 - 6,000 - 14,000 = -14,000.00 (to the borrower).
4. **Alternative table, refinance** (1026.38(e); Author). Loan amount $200,000.00. Total closing costs $6,000.00, of which $400.00 paid before closing. Total payoffs and payments $180,000.00. Expected Final column: 200,000.00; -6,000.00; 400.00; -180,000.00; Cash to Close 14,400.00 to the consumer. Closing Costs Financed = min(20,000, 6,000 - 400) = 5,600.00.
5. **Excess over legal limits and refund** (comment 19(f)(2)(v)-1; OI). Four charges under 1026.19(e)(3)(i) exceed their estimates by $30, $25, $25 and $15: excess $95. Charges under (e)(3)(ii) were estimated at $1,000 and total $1,190: excess $90. Expected: refund $185 and a corrected CD, both no later than 60 days after consummation.
6. **APR within tolerance** (comment 19(f)(2)(ii)-1.i.A; OI). Regular transaction. CD received Monday June 8 shows APR 7.00 percent. Consummation Thursday June 11. APR at consummation 7.10 percent. Expected: no new wait; corrected CD at or before consummation.
7. **APR outside tolerance** (comment 19(f)(2)(ii)-1.i.B; OI). Same facts, APR 7.15 percent. Expected: corrected CD and a new three-business-day wait. Boundary (Author): 7.125 percent is "not more than" 1/8 point above and is accurate.
8. **Product change** (comment 19(f)(2)(ii)-1.ii; OI). "Fixed Rate" changes to "5/1 Adjustable Rate": new wait. A later change to "3/1 Adjustable Rate": another new wait.
9. **Prepayment penalty** (comment 19(f)(2)(ii)-1.iii; OI). Penalty added on the day before consummation: new wait. Penalty later removed, no other change: corrected CD at or before consummation, no new wait.
10. **Seller credit after walk-through** (comment 19(f)(2)(i)-1.i; OI). CD received Monday, consummation Thursday. On Wednesday the seller agrees to a $500 credit. Expected: corrected CD at or before consummation, no new wait.
11. **Mailbox rule** (comment 19(f)(1)(ii)-2; OI). Consummation is scheduled for Thursday. CD mailed Thursday of the previous week: received Monday (Saturday counts, Sunday does not); compliant. CD mailed on the Monday before consummation: not compliant. CD hand-delivered on that Monday: compliant.
12. **Finance charge tolerance** (comments 22(a)(4)-1 and 38(o)-1.i; OI). A $75 fee omitted from the finance charge: finance charge accurate, and the APR that results from it is accurate even outside 1/8 point. Origination fees understated by $150: finance charge and total of payments both inaccurate. Any overstatement: accurate (1026.38(o)(2)(ii)).
13. **Total of payments tested alone** (comment 38(o)-1.ii; OI). Appraisal and inspection fees (not finance charges) understated by $150. Expected: total of payments inaccurate; finance charge accurate.
14. **Percentage rounding** (comment 37(o)(4)(ii)-1; OI). 2.4999 percent displays "2.5%". 7.005 percent displays "7.005%". 7.000 percent displays "7%".
