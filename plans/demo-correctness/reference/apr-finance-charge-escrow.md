# APR, finance charge, construction loans and escrow estimate: rule reference

This note gives the rule text and the official worked examples that a coding agent needs to specify, calculate and test the annual percentage rate (APR), the finance charge, the amount financed, the multiple-advance construction loan estimate and the escrow estimate. It covers 12 CFR part 1026 (Regulation Z) and 12 CFR 1024.17 (Regulation X). It is a reading aid for a proof of concept. It is not legal advice.

Date read: 2026-12-09

## Sources

| Section | URL |
| --- | --- |
| Appendix J to part 1026 (text of (a) to (b)(6)) | https://www.ecfr.gov/current/title-12/part-1026/appendix-Appendix%20J%20to%20Part%201026 |
| Appendix J (symbols, general equation, all examples, as images) | https://www.consumerfinance.gov/rules-policy/regulations/1026/j/ |
| Appendix D to part 1026 (text) | https://www.ecfr.gov/current/title-12/part-1026/appendix-Appendix%20D%20to%20Part%201026 |
| Appendix D (example images) | https://www.consumerfinance.gov/rules-policy/regulations/1026/d/ |
| 12 CFR 1026.2, 1026.3, 1026.4, 1026.17, 1026.18, 1026.22, 1026.37, 1026.38, 1026.43 | https://www.ecfr.gov/current/title-12/part-1026 |
| Supplement I to part 1026 (official commentary) | https://www.ecfr.gov/current/title-12/part-1026/appendix-Supplement%20I%20to%20Part%201026 |
| 12 CFR 1024.5, 1024.17, Appendix E to part 1024 | https://www.ecfr.gov/current/title-12/part-1024 |
| Version history used for the amendment check | https://www.ecfr.gov/api/versioner/v1/versions/title-12.json?part=1026 (and `part=1024`) |

How the sources were read:

- All regulation text came from the eCFR versioner API. The eCFR said title 12 was up to date as of 2026-12-07.
- Appendix J puts paragraphs (b)(7) to (c)(7) in images. The eCFR image host refused automated reading. The CFPB page gave the same content as images, and this note transcribes them.
- The Appendix D example images came from the Federal Register image store that the CFPB page links to (`s3.amazonaws.com/images.federalregister.gov/ER22DE11.000` to `.002`).
- law.cornell.edu was not necessary and was not used.
- Every APR below was recomputed from the transcribed inputs with the general equation. Each result rounds to the stated APR. The "Check" columns show the recomputed value. The "Check" values are not official.

## 1. Appendix J: the actuarial method

### 1.1 General rules

- (b)(1): The APR is the nominal annual rate. APR = unit-period rate × number of unit-periods in a year.
- (b)(2): The term begins on the date of consummation. If the finance charge begins to be earned on a later date, the term begins on that later date. The term ends on the date the last payment is due. If an advance is scheduled after that date, the term ends on the date of that advance.
- (b)(3)(i): A period is the interval between advances or between payments. It includes the interval from the date the finance charge begins to be earned to the first advance or the first payment after that date.
- (b)(3)(ii): A common period is any period that occurs more than once in a transaction.
- (b)(3)(iii): A standard interval of time is a day, a week, a semimonth, a month, or a multiple of a week or a month up to 1 year.
- (b)(3)(iv): All months are equal. Measure full months from a date in one month to the same date in another month. If payments are due on the last day of each month, measure from last day to last day. If payments are due on the 29th or 30th, use the last day of February when applicable.

### 1.2 Unit-period rule, (b)(4)

1. For all transactions other than a single advance, single payment transaction: the unit-period is the common period, not more than 1 year, that occurs most frequently.
2. If 2 or more common periods occur with equal frequency, use the smaller.
3. If there is no common period, the unit-period is the average of all periods, rounded to the nearest whole standard interval of time. If the average is equally near 2 standard intervals, use the lower.
4. For a single advance, single payment transaction: the unit-period is the term of the transaction, but not more than 1 year.

### 1.3 Number of unit-periods between 2 dates, (b)(5)

The number of days between 2 dates is the number of 24-hour intervals between them, (b)(5)(i). This is the actual calendar day count.

| Unit-period | Full unit-periods | Fraction | Unit-periods per year (w) |
| --- | --- | --- | --- |
| Month, (ii) | Months measured back from the later date | Days measured forward from the earlier date to the start of the first full unit-period, divided by 30 | 12 |
| Semimonth, (iii) | Days = 30 × full months measured back from the later date + remaining days. Divide by 15 | Remainder of that division, over 15 | 24 |
| Multiple of a month up to 11 months, (iii) | Same day count. Divide by 30 × months per unit-period | Remainder, over 30 × months per unit-period | 12 ÷ months per unit-period |
| Day, (iv) | Days between the dates | none | 365 |
| Week or multiple of a week, (iv) | Days between the dates ÷ days per unit-period | Remainder, over days per unit-period | 52 ÷ weeks per unit-period |
| Year, (v) | Full years (12 months each) measured back from the later date | Remaining months ÷ 12 if the remainder is a whole number of months. Otherwise remaining days ÷ 365 | 1 |

Single advance, single payment, term less than 1 year:

- (b)(5)(vi): If the term is a whole number of months, the number of unit-periods in the term is 1. w = 12 ÷ months in the term, or 365 ÷ days in the term.
- (b)(5)(vii): If the term is not a whole number of months, the number of unit-periods in the term is 1. w = 365 ÷ days in the term.

Example of the monthly rule (Appendix J (c)(1) example (ii)): advance 2-10-78, first payment 4-1-78. One month back from 4-1-78 is 3-1-78, so t = 1. From 2-10-78 to 3-1-78 is 19 days, so f = 19/30.

### 1.4 Fraction of a unit-period, (b)(6)

The rate for a fraction (less than 1) of a unit-period is the fraction multiplied by the rate per unit-period. This is why the equation uses `(1 + f*i)` for the fraction and `(1 + i)^t` for full unit-periods.

### 1.5 Symbols, (b)(7)

Symbols of the general equation:

| Symbol | Definition (as in the appendix) |
| --- | --- |
| A_k | The amount of the kth advance. |
| q_k | The number of full unit-periods from the beginning of the term of the transaction to the kth advance. |
| e_k | The fraction of a unit-period in the time interval from the beginning of the term of the transaction to the kth advance. |
| m | The number of advances. |
| P_j | The amount of the jth payment. |
| t_j | The number of full unit-periods from the beginning of the term of the transaction to the jth payment. |
| f_j | The fraction of a unit-period in the time interval from the beginning of the term of the transaction to the jth payment. |
| n | The number of payments. |
| i | The percentage rate of finance charge per unit-period, expressed as a decimal equivalent. |

Symbols used in the examples:

| Symbol | Definition |
| --- | --- |
| ä(x) | The present value of 1 per unit-period for x unit-periods, first payment due immediately. ä(x) = 1 + 1/(1+i) + 1/(1+i)^2 + ... + 1/(1+i)^(x-1) |
| w | The number of unit-periods per year. |
| I | w × i × 100 = the nominal annual percentage rate. |

### 1.6 General equation, (b)(8)

```
A_1/((1+e_1*i)*(1+i)^q_1) + A_2/((1+e_2*i)*(1+i)^q_2) + ... + A_m/((1+e_m*i)*(1+i)^q_m)
  =
P_1/((1+f_1*i)*(1+i)^t_1) + P_2/((1+f_2*i)*(1+i)^t_2) + ... + P_n/((1+f_n*i)*(1+i)^t_n)
```

Short form: `sum over k of A_k / ((1 + e_k*i) * (1+i)^q_k) = sum over j of P_j / ((1 + f_j*i) * (1+i)^t_j)`. Solve for i. Then APR = 100 × w × i.

Multiple advances: each advance is a term on the left side with its own q_k and e_k. The first advance usually has q = 0 and e = 0. The appendix also shows an equal method: move later advances to the right side as negative payments.

Implementation notes (from the examples, not separate rule text):

- The examples call A the "amount advanced". Section 1026.22(a)(1) says the APR relates the amount and timing of value received by the consumer to the amount and timing of payments made. Appendix D uses the amount financed (after prepaid finance charges) as A.
- In a regular series, payment j has t_j = t_1 + (j - 1) and the same fraction f as the first payment.

### 1.7 Special forms, (c)(1) to (c)(5)

Here A is the single advance, P the regular payment, P_1 an odd first payment, P_n an odd final payment, and t and f locate the first payment.

```
(c)(1) regular payments:      A = P*ä(n) / ((1+f*i)*(1+i)^t)
(c)(2) odd first payment:     A = [P_1 + P*ä(n-1)/(1+i)] / ((1+f*i)*(1+i)^t)
(c)(3) odd final payment:     A = [P*ä(n-1) + P_n/(1+i)^(n-1)] / ((1+f*i)*(1+i)^t)
(c)(4) odd first and final:   A = [P_1 + P*ä(n-2)/(1+i) + P_n/(1+i)^(n-1)] / ((1+f*i)*(1+i)^t)
(c)(5) single advance, single payment:
  Form 1, term less than 1 year:              I = 100*w*(P/A - 1)
  Form 2, term more than 1 and less than 2 years:
                                              I = (50/f) * { [ (1+f)^2 + 4*f*(P/A - 1) ]^(1/2) - (1+f) }
  Form 3, term exactly 1 year or a multiple:  I = 100 * [ (P/A)^(1/t) - 1 ]
  Form 4, any term (use iteration):           A = P / ((1+f*i)*(1+i)^t)
```

### 1.8 Precision and iteration, (b)(9)

- (b)(9)(ii): Carry all available decimals through the calculation. Do enough iterations to make virtually certain that the APR, when rounded to 2 decimals, is correct.
- The appendix states every example APR to 2 decimals. It obtained them with a 10 digit programmable calculator.
- The appendix method is linear interpolation. Step 1: evaluate the equation at an estimated rate I_1 to get A'. Step 2: evaluate at I_2 = I_1 + 0.1 to get A''. Step 3: I = I_1 + 0.1 × (A - A') / (A'' - A'). Step 4: repeat with the new I as I_1.
- Any other root-finding method is acceptable if it gives the Appendix J rate within the tolerance of 1026.22(a). See 1026.22(b)(2).
- Loan Estimate and Closing Disclosure: 1026.37(o)(4)(ii) and 1026.38(t)(4)(ii) say to round the exact APR to three decimal places and then drop trailing zeros.

## 2. Appendix J test vectors

All 21 examples were read from the CFPB images. Dates are month-day-year as printed (year 1978 to 1982). "t, f" locate the first payment unless the row says otherwise.

### 2.1 Iteration example, (b)(9)(i)

| ID | Inputs | Stated values | Check |
| --- | --- | --- | --- |
| J-b9 | A = 1000. 36 monthly payments of 33.61. First payment 1 unit-period after the advance. w = 12. Equation: A = 33.61 × ä(36) / (1+i) | I_1 = 12.50 gives A' = 1004.674391. I_2 = 12.60 gives A'' = 1003.235366. Interpolated I = 12.82483042. First iteration 12.82557859. Second iteration 12.82557529. APR = 12.83% | 12.8256 |

### 2.2 Single advance, level or odd payments, (c)(1) to (c)(4)

| ID | Example | A | Payments | n | Unit-period, w | Advance date | First payment date | t | f | Stated APR | Check |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| J-c1-i | (c)(1)(i) monthly, regular first period | 5000 | P = 230 | 24 | 1 month, 12 | 1-10-78 | 2-10-78 | 1 | 0 | 9.69% | 9.6857 |
| J-c1-ii | (c)(1)(ii) monthly, long first period | 6000 | P = 200 | 36 | 1 month, 12 | 2-10-78 | 4-1-78 | 1 | 19/30 | 11.82% | 11.8165 |
| J-c1-iii | (c)(1)(iii) semimonthly, short first period. Payments on the 1st and 16th | 5000 | P = 219.17 | 24 | 1/2 month, 24 | 2-23-78 | 3-1-78 | 0 | 6/15 | 10.34% | 10.3379 |
| J-c1-iv | (c)(1)(iv) quarterly, long first period | 10,000 | P = 385 | 40 | 3 months, 4 | 5-23-78 | 10-1-78 | 1 | 39/90 | 8.97% | 8.9708 |
| J-c1-v | (c)(1)(v) weekly, long first period | 500 | P = 17.60 | 30 | 1 week, 52 | 3-20-78 | 4-21-78 | 4 | 4/7 | 14.96% | 14.9622 |
| J-c2-i | (c)(2)(i) monthly, irregular first payment | 5000 | P_1 = 250, P = 230 | 24 | 1 month, 12 | 1-10-78 | 2-10-78 | 1 | 0 | 10.08% | 10.0829 |
| J-c2-ii | (c)(2)(ii) every 4 weeks, long first period, irregular first payment | 400 | P_1 = 39.50, P = 38.31 | 12 | 4 weeks, 13 | 3-18-78 | 4-20-78 | 1 | 5/28 | 28.50% | 28.4979 |
| J-c3-i | (c)(3)(i) monthly, irregular final payment | 5000 | P = 230, P_n = 280 | 24 | 1 month, 12 | 1-10-78 | 2-10-78 | 1 | 0 | 10.50% | 10.5005 |
| J-c3-ii | (c)(3)(ii) every 2 weeks, short first period, irregular final payment | 200 | P = 9.50, P_n = 30 | 20 | 2 weeks, 26 | 4-3-78 | 4-11-78 | 0 | 8/14 | 12.22% | 12.2249 |
| J-c4-i | (c)(4)(i) monthly, irregular first and final payments | 5000 | P_1 = 250, P = 230, P_n = 280 | 24 | 1 month, 12 | 1-10-78 | 2-10-78 | 1 | 0 | 10.90% | 10.8955 |
| J-c4-ii | (c)(4)(ii) every two months, short first period, irregular first and final payments | 8000 | P_1 = 449.36, P = 465, P_n = 200 | 20 | 2 months, 6 | 1-10-78 | 3-1-78 | 0 | 52/60 | 7.30% | 7.3018 |

The appendix shows the day counts. J-c1-iv: 7-1-78 to 10-1-78 is 1 unit-period, 6-1-78 to 7-1-78 is 1 month = 30 days, 5-23-78 to 6-1-78 is 9 days, so f = 39/90. J-c1-v: 3-24-78 to 4-21-78 is 4 unit-periods, 3-20-78 to 3-24-78 is 4 days. J-c4-ii: 2-1-78 to 3-1-78 is 1 month, 1-10-78 to 2-1-78 is 22 days, so f = 52/60. The printed value of w for J-c4-ii is not in the image. The value 6 follows from (b)(5)(iii).

### 2.3 Single advance, single payment, (c)(5)

| ID | Example | A | P | Unit-period, w | Advance | Payment | t | f | Stated APR | Form | Check |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| J-c5-i | (i) term less than 1 year, in days | 1000 | 1080 | 255 days, 365/255 | 1-3-78 | 9-15-78 | 1 | 0 | 11.45% | 1 or 4 | 11.4510 |
| J-c5-ii | (ii) term less than 1 year, exact months | 1000 | 1044 | 6 months, 2 | 7-15-78 | 1-15-79 | 1 | 0 | 8.80% | 1 or 4 | 8.8000 |
| J-c5-iii | (iii) more than 1 and less than 2 years, fraction in exact months | 1000 | 1135.19 | 1 year, 1 | 7-17-78 | 1-17-80 | 1 | 6/12 | 8.76% | 2 or 4 | 8.7570 |
| J-c5-iv | (iv) exactly 2 years | 1000 | 1240 | 1 year, 1 | 1-3-78 | 1-3-80 | 2 | 0 | 11.36% | 3 or 4 | 11.3553 |

### 2.4 Complex single advance transactions, (c)(6)

**J-c6-i, skipped payment loan (payments every 4 weeks).** Stated APR 12.00%. Check 11.9951.

- Advance 2135 on 1-25-78. 24 payments of 100. Payments are due every 4 weeks from 2-20-78. In a month in which 2 payments would be due, only the first is made. The next payment is delayed by 2 weeks to place it in the next month.
- Unit-period 4 weeks. w = 52/4 = 13.
- Series 1: 9 payments, first at t = 0, f = 26/28 (26 days after 1-25-78).
- Series 2: 6 payments, first at t = 10, f = 12/28.
- Series 3: 6 payments, first at t = 16, f = 26/28.
- Series 4: 3 payments, first at t = 23, f = 12/28.
- Equation: 2135 = 100ä(9)/(1+(26/28)i) + 100ä(6)/((1+(12/28)i)(1+i)^10) + 100ä(6)/((1+(26/28)i)(1+i)^16) + 100ä(3)/((1+(12/28)i)(1+i)^23).

**J-c6-ii, skipped payment loan plus single payments.** Stated APR 10.22%. Check 10.2154.

- Advance 7350 on 3-3-78. Unit-period 1 month. w = 12.
- 3 monthly payments of 1000 from 9-15-78: t = 6, f = 12/30.
- 1 payment of 2000 on 3-15-79: t = 12, f = 12/30.
- 3 monthly payments of 750 from 9-15-79: t = 18, f = 12/30.
- 1 payment of 1000 on 2-1-80: t = 22, f = 29/30.

**J-c6-iii, mortgage with varying payments.** Stated APR 9.80%. Check 9.8001.

- Advance 39,688.56 (net) on 4-10-78. 360 monthly payments from 6-1-78. Unit-period 1 month. w = 12.
- From 5-1-78 to 6-1-78 is 1 unit-period (t = 1). From 4-10-78 to 5-1-78 is 21 days (f = 21/30).
- The payment is the same for 12 months at a time:

| Year | Payment | Year | Payment | Year | Payment |
| --- | --- | --- | --- | --- | --- |
| 1 | 291.81 | 11 | 385.76 | 21 | 380.43 |
| 2 | 300.18 | 12 | 385.42 | 22 | 379.60 |
| 3 | 308.78 | 13 | 385.03 | 23 | 378.68 |
| 4 | 317.61 | 14 | 384.62 | 24 | 377.69 |
| 5 | 326.65 | 15 | 384.17 | 25 | 376.60 |
| 6 | 335.92 | 16 | 383.67 | 26 | 375.42 |
| 7 | 345.42 | 17 | 383.13 | 27 | 374.13 |
| 8 | 355.15 | 18 | 382.54 | 28 | 372.72 |
| 9 | 365.12 | 19 | 381.90 | 29 | 371.18 |
| 10 | 375.33 | 20 | 381.20 | 30 | 369.50 |

### 2.5 Multiple advance transactions, (c)(7)

**J-c7-i, construction loan.** Stated APR 10.25%. Check 10.2501.

- Three advances of 20,000 on 4-10-79, 6-12-79 and 9-18-79.
- 240 monthly payments of 612.36 from 12-10-79. Unit-period 1 month. w = 12.
- From 4-10-79 to 6-12-79 is (2 + 2/30) unit-periods. To 9-18-79 is (5 + 8/30). To 12-10-79 is 8.
- General equation inputs: advances (q, e) = (0, 0), (2, 2/30), (5, 8/30). Payments at t = 8 to 247, f = 0.
- Appendix form: 20,000 = 612.36ä(240)/(1+i)^8 - 20,000/((1+(2/30)i)(1+i)^2) - 20,000/((1+(8/30)i)(1+i)^5).

**J-c7-ii, student loan.** Stated APR 32.04%. Check 32.0427.

- 8 advances: 1800 on 9-5-78, 9-5-79, 9-5-80 and 9-5-81. 1000 on 1-5-79, 1-5-80, 1-5-81 and 1-5-82.
- 50 monthly payments of 240 from 7-1-78, before the first advance. Unit-period 1 month. w = 12.
- The zero point is the date of the first payment, because it precedes the first advance.
- Advances of 1800 at q = 2, 14, 26, 38, each with e = 4/30. Advances of 1000 at q = 6, 18, 30, 42, each with e = 4/30.
- Payments at t = 0 to 49, f = 0.

## 3. Accuracy tolerance and minor variations

### 3.1 12 CFR 1026.22(a)

- (a)(1): Determine the APR with the actuarial method or the United States Rule method. Appendix J explains the actuarial method.
- (a)(2), general rule: the APR is accurate if it is not more than 1/8 of 1 percentage point (0.125) above or below the APR determined under (a)(1).
- (a)(3), irregular transaction: the APR is accurate if it is not more than 1/4 of 1 percentage point (0.25) above or below.
- Definition, (a)(3): "an irregular transaction is one that includes one or more of the following features: multiple advances, irregular payment periods, or irregular payment amounts (other than an irregular first period or an irregular first or final payment)."
- Result: an odd first period, an odd first payment or an odd final payment alone keeps the 1/8 tolerance. Multiple advances, skipped payments or varying payment amounts give the 1/4 tolerance.
- Comment 22(a)(3)-1: the 1/4 tolerance may be used for a construction loan with advances as construction progresses, for payments that vary with the consumer's seasonal income, and for graduated payment schedules. It does not apply to a variable-rate loan whose initial disclosures use a regular amortization schedule.
- (a)(4), mortgage loans: for a transaction secured by real property or a dwelling, the disclosed APR is also accurate if it results from the disclosed finance charge and that finance charge is accurate under 1026.18(d)(1) or 1026.38(o)(2). Those paragraphs treat the finance charge as accurate if it is understated by no more than $100 or is overstated.
- (a)(5) gives one more mortgage tolerance. It is not summarized here.

Commentary test vector (comment 22(a)(1)-4, step rates): loan 10,000, 5 years, monthly payments 210.71 for years 1 and 2, 220.25 for years 3 and 4, 222.59 for year 5. Composite APR 10.75 percent. Check 10.7516.

### 3.2 12 CFR 1026.17(c)(3) and (c)(4)

(c)(3): the creditor may disregard the effects of these in calculations and disclosures:

1. Payments must be collected in whole cents.
2. Dates of scheduled payments and advances may change because the scheduled date is not a business day.
3. Months have different numbers of days.
4. The occurrence of leap year.

(c)(4): the creditor may disregard an irregularity in the first period within the limits below, and any payment schedule irregularity that results from it.

| Term of the transaction | First period may be shorter than a regular period by | First period may be longer than a regular period by |
| --- | --- | --- |
| Less than 1 year | not more than 6 days | not more than 13 days |
| At least 1 year and less than 10 years | not more than 11 days | not more than 21 days |
| At least 10 years | any amount ("a first period shorter than") | not more than 32 days |

Commentary to 17(c)(4):

- Comment 2: the first period runs from the date the finance charge begins to be earned to the date of the first payment. The term runs from that same date to the final payment. The regular period is the most common interval between payments.
- Comment 2.ii: for monthly, semimonthly or multi-month regular periods, the creditor may measure the periods in actual days or with an assumed 30-day month. For other periods, use actual days.
- Comment 3: the creditor may use the rule for some disclosures and not others. For example, ignore the variation for the APR but use it for the finance charge and payment schedule.
- Comment 4: prepaid finance charges, including "odd-days" or "per-diem" interest paid at or before closing, may not be treated as the first payment.

## 4. Finance charge and amount financed

### 4.1 Definition, 12 CFR 1026.4(a)

The finance charge is the cost of consumer credit as a dollar amount. It includes any charge payable directly or indirectly by the consumer and imposed directly or indirectly by the creditor as an incident to or a condition of the extension of credit. It does not include a charge of a type payable in a comparable cash transaction.

### 4.2 Inclusion and exclusion table

| Charge | Treatment | Cite |
| --- | --- | --- |
| Interest, time price differential, add-on or discount amounts | Include | 1026.4(b)(1) |
| Service, transaction, activity and carrying charges | Include | 1026.4(b)(2) |
| Points, loan fees, assumption fees, finder's fees and similar charges | Include | 1026.4(b)(3) |
| Appraisal, investigation and credit report fees | Include, unless excluded by (c)(7) for real estate | 1026.4(b)(4) |
| Premiums for guarantee or insurance that protects the creditor against default or credit loss (for example mortgage guaranty insurance) | Include, for the period the creditor requires the insurance | 1026.4(b)(5), comment 4(b)(5)-1 |
| Credit life, accident, health or loss-of-income insurance premiums | Include, unless the conditions of (d)(1) are met | 1026.4(b)(7), (d)(1) |
| Property or liability insurance premiums written in connection with the credit | Include, unless the conditions of (d)(2) are met | 1026.4(b)(8), (d)(2) |
| Debt cancellation or debt suspension charges | Include, unless the conditions of (d)(3) are met | 1026.4(b)(10), (d)(3) |
| Inspection and handling fees for staged disbursement of construction-loan proceeds | Include | comment 4(a)-1.ii.A |
| Third-party charge | Include if the creditor requires the use of a third party (even if the consumer can choose it), or retains a portion (to the extent retained) | 1026.4(a)(1) |
| Closing agent charge | Include only if the creditor requires the particular service, requires the charge, or retains a portion (to the extent retained) | 1026.4(a)(2) |
| Mortgage broker fee | Include, even if the creditor does not require a broker and keeps none of the fee | 1026.4(a)(3) |
| Application fee charged to all applicants | Exclude | 1026.4(c)(1) |
| Charges for actual unanticipated late payment, default or delinquency | Exclude | 1026.4(c)(2) |
| Seller's points | Exclude | 1026.4(c)(5) |
| Title examination, abstract of title, title insurance, property survey and similar fees | Exclude if bona fide and reasonable, in a transaction secured by real property or a residential mortgage transaction | 1026.4(c)(7)(i) |
| Fees to prepare loan-related documents (deeds, mortgages, reconveyance or settlement documents) | Exclude, same condition | 1026.4(c)(7)(ii) |
| Notary and credit-report fees | Exclude, same condition | 1026.4(c)(7)(iii) |
| Property appraisal fees, and inspection fees to assess value or condition if done before closing, including pest-infestation and flood-hazard determinations | Exclude, same condition | 1026.4(c)(7)(iv) |
| Amounts paid into escrow or trustee accounts, if the amounts would not otherwise be in the finance charge | Exclude, same condition | 1026.4(c)(7)(v) |
| Taxes and fees prescribed by law and paid to public officials to perfect, release or satisfy a security interest | Exclude if itemized and disclosed | 1026.4(e)(1) |
| Taxes on security instruments required for recording | Exclude if itemized and disclosed | 1026.4(e)(3) |
| Charges absorbed by the creditor as a cost of doing business | Not a finance charge | comment 4(a)-2 |

Insurance conditions in 1026.4(d):

- (d)(1), voluntary credit insurance: (i) the creditor does not require the coverage and discloses this in writing; (ii) the premium for the initial term is disclosed in writing; (iii) the consumer signs or initials an affirmative written request after the disclosures.
- (d)(2), property insurance: (i) the consumer may obtain the coverage from a person of the consumer's choice, and this is disclosed; (ii) if the coverage is obtained from or through the creditor, the premium for the initial term is disclosed.
- (d)(3), voluntary debt cancellation or suspension: not required by the creditor and disclosed in writing; fee for the initial term disclosed; affirmative written request.

Other rules:

- Comment 4(c)(7)-3: the (c)(7) exclusion covers only charges imposed solely with the initial decision to grant credit. A fee for services during the loan term (for example later flood or tax-lien checks) is a finance charge.
- 1026.4(f): do not deduct interest or other income on the consumer's deposits when you compute the finance charge.
- Paragraphs (b)(2) (part), (b)(11), (b)(12) and (c)(3) concern prepaid accounts and overdraft credit. They do not apply to a closed-end farm or mortgage loan.

### 4.3 Amount financed

12 CFR 1026.18(b): the amount financed is calculated by:

1. Determining the principal loan amount or the cash price (subtracting any downpayment);
2. Adding any other amounts that are financed by the creditor and are not part of the finance charge; and
3. Subtracting any prepaid finance charge.

12 CFR 1026.2(a)(23): "Prepaid finance charge means any finance charge paid separately in cash or by check before or at consummation of a transaction, or withheld from the proceeds of the credit at any time."

Formula: `amount financed = principal loan amount + other financed amounts that are not finance charges - prepaid finance charges`.

Commentary examples (comment 18(b)(3)-1):

| Case | Principal loan amount chosen | Prepaid finance charge deducted | Amount financed |
| --- | --- | --- | --- |
| Loan 2,500, loan fee 40 paid separately in cash at closing | 2,500 | 40 | 2,460 |
| Loan request 2,500, fee 40 financed, note face 2,540, principal taken as 2,540 | 2,540 | 40 | 2,500 |
| Same, principal taken as 2,500 | 2,500 | 0 | 2,500 |

12 CFR 1026.38(o) (Closing Disclosure "Loan Calculations" table) requires the Total of Payments, Finance Charge, Amount Financed, APR and Total Interest Percentage. It gives no separate formula for the amount financed. Its statement for the amount financed is "The loan amount available after paying your upfront finance charge." The finance charge and the total of payments are each treated as accurate if understated by no more than $100 or overstated.

## 5. Multiple-advance construction loans

### 5.1 12 CFR 1026.17(c)(6)

- (i): "A series of advances under an agreement to extend credit up to a certain amount may be considered as one transaction."
- (ii): "When a multiple-advance loan to finance the construction of a dwelling may be permanently financed by the same creditor, the construction phase and the permanent phase may be treated as either one transaction or more than one transaction."
- Comment 17(c)(6)-5: if the creditor discloses two transactions, it must allocate to the construction phase the finance charges that would not be imposed but for the construction financing (for example inspection and handling fees). All other finance charges go to the permanent phase.

### 5.2 Appendix D estimate method

Use Appendix D when the actual schedule of advances is not known. Its use is optional (comment app. D-1). Let C = commitment amount, r = contract interest rate per year, M = construction period in months, PFC = prepaid finance charge.

**Part I: construction period disclosed separately.**

| Item | A. Interest payable only on the amount advanced | B. Interest payable on the entire commitment |
| --- | --- | --- |
| Estimated interest | (C/2) × r × M/12 | C × r × M/12 |
| Estimated APR | Assume a single payment loan that matures at the end of construction. Finance charge = estimated interest + PFC. Amount financed for computation = C/2 - PFC | Same. The amount financed for computation is also C/2 - PFC |
| Repayment schedule | Number and amounts of interest payments may be omitted under 1026.18(g). State that interest payments are required and their timing | Disclose the interest payments |
| Amount financed for disclosure | C - PFC | C - PFC |

The example computes the APR as `(finance charge ÷ (C/2 - PFC)) × 100 ÷ M × 12`. This is Appendix J Form 1 with w = 12/M.

**Part II: construction and permanent financing disclosed as one transaction.**

1. Estimate the construction interest as in Part I (A.1: half the commitment; A.2: the entire commitment).
2. For the APR computation, treat the estimated construction interest as a prepaid finance charge. Do not treat it as a prepaid finance charge for disclosure.
3. The number of payments does not include interest-only payments made during construction.
4. The first payment period is one-half of the construction period plus the period between the end of construction and the amortization payment.
5. Disclose the amount financed as C - PFC.
6. Repayment schedule: for A.1 loans not subject to 1026.19(e) and (f), omit the construction interest-only payments but state that they are required and when. For A.2 loans, and for A.1 loans subject to 1026.19(e) and (f), include them.

### 5.3 Appendix D worked examples

Common inputs: commitment 50,000, interest 10.5%, construction period 5 months, prepaid finance charge 2 points (1,000).

**Part I example.**

| Line | (A) Interest on amount advanced | (B) Interest on entire commitment |
| --- | --- | --- |
| Estimated interest | 25,000 × .105 ÷ 12 × 5 = 1,093.75 | 50,000 × .105 ÷ 12 × 5 = 2,187.50 |
| Estimated APR | (1,093.75 + 1,000) × 100 ÷ 5 × 12 ÷ (25,000 - 1,000) = 20.94% | (2,187.50 + 1,000) × 100 ÷ 5 × 12 ÷ (25,000 - 1,000) = 31.88% |
| Amount financed | 49,000.00 | 49,000.00 |
| Prepaid finance charge | 1,000.00 | 1,000.00 |
| Finance charge (estimate) | 2,093.75 | 3,187.50 |
| APR (estimate) | 20.94% | 31.88% |
| Repayment | One payment of principal of 50,000 on 12-12-80. Interest on the amount of credit outstanding will be paid monthly | 4 monthly payments of 437.50 beginning 8-12-80, and a final payment of 50,437.50 on 12-12-80 |
| Total of payments (estimate) | 51,093.75 | 52,187.50 |

**Part II example.** Add 30-year permanent financing at the same rate with monthly amortization payments of 457.37.

| Line | Interest on amount advanced | Interest on entire commitment |
| --- | --- | --- |
| Estimated construction interest | 1,093.75 | 2,187.50 |
| 360 × 457.37 | 164,653.20 | 164,653.20 |
| Less principal | 50,000.00 | 50,000.00 |
| Interest on permanent financing | 114,653.20 | 114,653.20 |
| Estimated total finance charge (plus construction interest, plus points 1,000), also the disclosed finance charge (estimate) | 116,746.95 | 117,840.70 |
| Estimated amount financed for computation (50,000 less construction interest, less points) | 47,906.25 | 46,812.50 |
| Number of payments | 360 | 360 |
| Payment amount | 457.37 | 457.37 |
| First payment period | (5 ÷ 2) + 1 = 3 1/2 months | 3 1/2 months |
| Estimated APR (actuarial) | 10.75% | 11.03% |
| Estimated APR (Volume I tables), also the disclosed APR (estimate) | 11% | 11.25% |
| Disclosed amount financed | 49,000.00 | 49,000.00 |
| Disclosed prepaid finance charge | 1,000.00 | 1,000.00 |
| Repayment | Interest on the amount of credit outstanding during the construction period will be paid monthly, followed by 360 monthly payments of 457.37 beginning 1-12-81 | 5 monthly payments of 437.50 beginning 8-12-80, followed by 360 monthly payments of 457.37 beginning 1-12-81 |
| Total of payments (estimate) | 165,746.95 | 166,840.70 |

Notes on the Part II example:

- In Appendix J terms the actuarial case is: A = 47,906.25 (or 46,812.50), n = 360, P = 457.37, unit-period 1 month, t = 3, f = 15/30. Check: 10.7523 and 11.0342.
- The Volume I lines use finance charge per $100: 11,674,695 ÷ 47,906.25 = 243.70 and 11,784,070 ÷ 46,812.50 = 251.73. The first period adjustment is 3 months, 15 days. Comment app. D-4 says the tables are not required. Other computation tools may be used.
- Comment app. D-5.ii (interest reserve with automatic deduction): with the Part I(A) inputs, the estimated interest is 1,117.68 (1,093.75 plus 23.93, where 23.93 assumes half of 1,093.75 is outstanding for the construction period). The estimated APR is 21.18%.

## 6. Escrow estimate

### 6.1 Loan Estimate, 12 CFR 1026.37(c)

- (c)(2)(iii): the projected payments table shows "The amount payable into an escrow account to pay some or all of the charges described in paragraph (c)(4)(ii), as applicable, labeled 'Escrow,' together with a statement that the amount disclosed can increase over time".
- Comment 37(c)(2)(iii)-1: disclose "0" if no escrow account will be established. Disclose "—" if an account exists but a particular payment has no escrow amount.
- (c)(4)(ii): under the label "Taxes, Insurance & Assessments", disclose "The sum of the charges identified in § 1026.43(b)(8), other than amounts identified in § 1026.4(b)(5), expressed as a monthly amount, even if no escrow account for the payment of some or any of such charges will be established".
- 1026.43(b)(8): "Mortgage-related obligations mean property taxes; premiums and similar charges identified in § 1026.4(b)(5), (7), (8), and (10) that are required by the creditor; fees and special assessments imposed by a condominium, cooperative, or homeowners association; ground rent; and leasehold payments."
- So the (c)(4)(ii) amount leaves out mortgage insurance (the 1026.4(b)(5) amounts). Mortgage insurance has its own line under (c)(2)(ii).
- (c)(5), calculation of taxes and insurance: estimated property taxes and homeowner's insurance shall reflect (i) the taxable assessed value of the real property after consummation, including the value of improvements on the property or to be constructed on the property, if known, whether or not the loan finances the construction; and (ii) the replacement costs of the property during the initial year after the transaction, for the 1026.4(b)(8) amounts.
- Rounding, 1026.37(o)(4)(i): round the (c)(2)(iii) and (c)(4)(ii) amounts to the nearest whole dollar. Do not round the monthly amounts in the (g)(3) "Initial Escrow Payment at Closing" lines.
- Comment 37(g)(3)-2: the Loan Estimate does not include the aggregate escrow adjustment.

### 6.2 Closing Disclosure, 12 CFR 1026.38

- (c)(1): disclose the same projected payments information. The estimated escrow payment (i) for transactions subject to RESPA is determined under the escrow account analysis of 12 CFR 1024.17; (ii) for transactions not subject to RESPA may be determined under 1024.17 or in the manner of 1026.37(c)(5).
- Comment 38(c)(1)-1: the Closing Disclosure amount is accurate if it differs from the Loan Estimate because of the 1024.17 analysis.
- (g)(3): itemize each escrow amount, then "the applicable aggregate adjustment pursuant to 12 CFR 1024.17(d)(2)" labeled "aggregate adjustment", then the total. The aggregate adjustment is the last item (comment 38(g)(3)-2).
- (l)(7)(i)(A): the "Escrow" table shows "Escrowed Property Costs over Year 1" (the monthly escrow payment multiplied by the number of periodic payments scheduled to the escrow account in the first year), "Non-Escrowed Property Costs over Year 1", "Initial Escrow Payment" (the (g)(3) total) and "Monthly Escrow Payment".

### 6.3 Regulation X, 12 CFR 1024.17

- (c)(1)(i), at creation of the account: the servicer may charge an amount sufficient to pay the charges attributable to the period from the date the items were last paid until the initial payment date. The amount is computed so that the lowest month end target balance projected for the escrow account computation year is zero. In addition, the servicer may charge a cushion no greater than one-sixth (1/6) of the estimated total annual payments from the escrow account.
- (c)(1)(ii), during the life of the account: the monthly charge is one-twelfth (1/12) of the total annual escrow payments that the servicer reasonably anticipates. The servicer may add an amount to maintain a cushion no greater than 1/6 of the estimated total annual payments.
- (c)(4): all servicers must use the aggregate accounting method.
- (c)(5): the cushion must be no greater than 1/6 of the estimated total annual disbursements.
- (c)(7), estimates: use the known charge for the next computation year. If it is unknown, the servicer may use the preceding year's charge, or that charge modified by not more than the most recent year's change in the national CPI for all urban consumers. For unassessed new construction, the servicer may use the assessment of comparable residential property in the market area.
- (c)(8): if the loan documents set a lower cushion, the loan documents apply.
- (b), definitions: the escrow account computation year is a 12-month period that begins with the borrower's initial payment date.
- (d)(1): the steps give maximum limits. The servicer may use a lower cushion or no cushion.
- (d)(2)(i)(C): the cushion is two months of the borrower's escrow payments, or a lesser amount specified by state law or the mortgage document.
- (g)(1), initial escrow account statement: the servicer conducts the analysis before it establishes the account. It submits the statement to the borrower at settlement or within 45 calendar days of settlement, for an account established as a condition of the loan.
- (g)(1)(i), content: the monthly mortgage payment; the portion that goes into escrow; an itemization of the estimated taxes, insurance premiums and other charges expected to be paid from the account in the computation year, with the anticipated disbursement dates; the amount selected as cushion; and a trial running balance.
- (g)(2): for an account established after settlement and not a condition of the loan, the statement is due within 45 calendar days of the date the account is established.

### 6.4 Calculation steps for the initial escrow deposit, 1024.17(d)(2)

1. List each estimated disbursement and its month for the 12 months that begin with the initial payment date. Use a disbursement date on or before the earlier of the discount deadline or the penalty deadline.
2. Monthly payment = total annual disbursements ÷ 12.
3. Project the trial running balance from a start of zero: balance = previous balance + monthly payment - disbursements of the month.
4. Find the lowest monthly balance. Add to the first balance the amount that brings the lowest balance to zero. Adjust all other balances by the same amount.
5. Add the cushion to all balances. Cushion ≤ total annual disbursements ÷ 6.
6. Initial deposit = step 4 amount + cushion.

### 6.5 Worked example, Appendix E to part 1024 (aggregate analysis)

Assumptions: school taxes 360, disbursed September 20. County property taxes 1,200: 500 disbursed July 25 and 700 disbursed December 10. Cushion one-sixth of estimated annual disbursements. Settlement May 15. First payment July 1.

Derived values: annual disbursements 1,560. Monthly payment 130. Lowest step 1 balance -780. Cushion 260. Initial deposit 1,040.

| Month | Payment | Disbursement | Step 1 balance | Step 2 balance | Step 3 balance |
| --- | --- | --- | --- | --- | --- |
| Jun (start) | 0 | 0 | 0 | 780 | 1040 |
| Jul | 130 | 500 | -370 | 410 | 670 |
| Aug | 130 | 0 | -240 | 540 | 800 |
| Sep | 130 | 360 | -470 | 310 | 570 |
| Oct | 130 | 0 | -340 | 440 | 700 |
| Nov | 130 | 0 | -210 | 570 | 830 |
| Dec | 130 | 700 | -780 | 0 | 260 |
| Jan | 130 | 0 | -650 | 130 | 390 |
| Feb | 130 | 0 | -520 | 260 | 520 |
| Mar | 130 | 0 | -390 | 390 | 650 |
| Apr | 130 | 0 | -260 | 520 | 780 |
| May | 130 | 0 | -130 | 650 | 910 |
| Jun | 130 | 0 | 0 | 780 | 1040 |

Appendix E also shows a single-item analysis of the same case. Its step 3 start balances are 800 (taxes) and 330 (school taxes), a sum of 1,130. The difference from the aggregate deposit is 1,040 - 1,130 = -90. This note derives that -90 as the size of the "aggregate adjustment". Appendix E does not print it.

### 6.6 Coverage caution for a Farm Credit lender

- 12 CFR 1026.3(a)(1) exempts from Regulation Z "An extension of credit primarily for a business, commercial or agricultural purpose."
- 12 CFR 1024.5(b)(2) exempts the same credit from Regulation X: "An extension of credit primarily for a business, commercial, or agricultural purpose, as defined by 12 CFR 1026.3(a)(1) of Regulation Z."
- 12 CFR 1024.5(b)(3) exempts temporary financing such as a construction loan, with exceptions. A construction loan that may convert to permanent financing by the same lender is covered.
- The product specification must say which loans it treats as covered consumer credit. This note does not decide that.

## 7. Amendments in 2024, 2025 and 2026

The eCFR version history lists every dated change to each section.

| Provision | Last change before 2024 (eCFR history starts 2017-01-01) | Changes in 2024 to 2026 |
| --- | --- | --- |
| Appendix J to part 1026 | none since 2017-01-01 | None found |
| Appendix D to part 1026 | none since 2017-01-01 | None found |
| 1026.17 | none since 2017-01-01 | None found |
| 1026.18 | 2021-03-01 | None found |
| 1026.22 | none since 2017-01-01 | None found |
| 1024.17 | 2017-10-19 | None found |
| Appendix E to part 1024, 1024.5 | none since 2017-01-01 | None found |
| 1026.4 | 2019-04-01 | 89 FR 106837 (Dec. 30, 2024). New text appears in the eCFR from 2025-10-01. It changes (b)(2) and (c)(3) and adds (b)(12), all about overdraft credit on a "covered asset account". No effect on closed-end loans |
| 1026.37 | 2021-03-01 | 90 FR 2502 (Jan. 10, 2025). New text appears from 2026-03-01. It adds paragraph (p) for PACE transactions. Paragraph (c) is unchanged |
| 1026.38 | 2017-10-10 | 2024-07-08: a punctuation correction to the "Loan Amount" label. 90 FR 2502: adds paragraph (u) for PACE transactions from 2026-03-01. Paragraphs (c), (g)(3), (l)(7) and (o) are unchanged |
| 1026.43 | 2022-01-01 | 90 FR 2502 (PACE). Comment 43(b)(8)-2 now ends with: "Any payments for pre-existing PACE transactions are considered property taxes for purposes of § 1026.43(b)(8)." |
| Supplement I to part 1026 | many | Many issues (latest 2026-11-30). The comments quoted in this note for 17(c)(4), 17(c)(6), 22(a), 18(b), 2(a)(23), 4(a), 4(c)(7), 37(c)(4), 38(c), Appendix D and Appendix J are identical to the text of 2023-12-31 |

PACE (Property Assessed Clean Energy) changes matter only if the product makes PACE loans. For a PACE transaction, 1026.37(p)(1)(ii) removes the "Escrow" line and 1026.38(u)(6) removes the escrow account disclosure.

## 8. NOT VERIFIED

- Appendix J (b)(9)(i) lead-in sentence: NOT VERIFIED. Neither source showed it as text. The inputs of vector J-b9 (1000, 36 payments of 33.61) come from the equation image and from recomputation.
- Appendix J images on ecfr.gov: NOT VERIFIED against the CFPB images. The eCFR image host refused automated reading.
- Legal status of the 2024 overdraft amendment to 1026.4 (89 FR 106837): NOT VERIFIED. The eCFR showed the text as current on 2026-12-07. This note did not check for a later statute or court order.
- Public Guidance Documents named in 1024.17 ("Initial Escrow Account Disclosure Statement—Example" and others): NOT VERIFIED. They were not read.
- Regulation Z Annual Percentage Rate Tables (Volume I and II): NOT VERIFIED. They were not read. The 11% and 11.25% figures in the Appendix D example depend on them.
- Commentary to 1026.37(c)(5): none found in Supplement I.
- "Check" values and the -90 aggregate adjustment are this note's own arithmetic. They are not official numbers.
