# Institution decisions: the research record

This file is the research record for step `a03-institution`. It gives a working answer for each question that the specification leaves to the institution, its counsel and its compliance officer (Part III of the specification, and the parameters that Part II marks **[P]**).

**These are working assumptions of a proof of concept. No lawyer made them. This is not legal advice.** The project owner plays the institution, its counsel and its compliance specialist, so that the work is not blocked. A real counsel and a real compliance officer must review each answer before any real use.

How the answers were found: on 2026-12-04 a research pass read what agencies and real Farm Credit System institutions published. Each source below was fetched and read on that date. Each quote is word for word and is shorter than 40 words. Where no published example was found, the record says so, and the answer is a project choice.

How to use this record:

- Part 1 is the profile of the fictional institution and the value of each parameter. Step `a03-institution` copies these values. It does not change them.
- Part 2 is the research: the question, the answer, the basis, the sources and the confidence.
- Part 3 lists what was not found and what a person must verify.
- A source link that is not in this file must not appear in the product documents.

## Part 1: The fictional institution and its parameter values

### 1.1 Profile

| Item | Value | Basis |
| --- | --- | --- |
| Name | Demonstration Farm Credit, ACA | Invented. No real institution has this name. Never present it as a real institution. |
| Type | `ACA` (an agricultural credit association with a production credit association and a federal land credit association as subsidiaries) | The common structure of the associations in the research (P-2, OI-01). |
| Chartered territory | 25 counties in central Iowa that touch each other (table 1.3) | Invented. Real associations have one-state territories of this kind (P-2: 79 counties, 99 counties). The proof of concept uses 25 counties to keep the data small. The real lender for these counties is not this institution. |
| Size | Loans of $1,670,000,000 at the last fiscal year end; total assets of about $1.74 billion | The figures of a real association of medium size (P-3, OI-02), rounded. |
| Time zone | America/Chicago | Follows from the territory. |
| Home loans | Closed-end rural home loans, held in portfolio. No open-end lines in the proof of concept. | OI-01, OI-08. |

### 1.2 Institution parameters

The names are the names of the design (`plans/los-poc/architecture.md`, appendix). `Decision` is the ID of the decision in this record. Use `effective_from` `2026-01-01` for each row.

| Parameter | Value | Type | Unit | Decision | Note |
| --- | --- | --- | --- | --- | --- |
| `institution_name` | Demonstration Farm Credit, ACA | Text | | P-0 | Invented. |
| `institution_type` | ACA | Code | | P-0 | |
| `lending_limit_base` | 200000000.00 | Money | USD | P-3 | An estimate in the range that P-3 gives. Equal to the base of acceptance test AT-12. |
| `lending_limit_base_as_of` | 2027-02-28 | Date | | P-3 | The end of the month before the demonstration date (12 CFR 614.4351: the base is calculated each month as of the end of the month before). |
| `outstanding_loans_prior_fye` | 1670000000.00 | Money | USD | P-3 | The 2025 figure of the model institution, used as a stand-in for fiscal year 2026. |
| `hmda_reporter_closed_end` | Y | Tri | | OI-01 | |
| `hmda_reporter_open_end` | N | Tri | | OI-01 | |
| `hmda_lei` | DEMO00FARMCREDIT0000 | Text | | P-12 | Invented. Not a valid identifier: the two check digits are not correct. A real institution uses its own identifier. |
| `hpml_small_creditor_escrow_exempt` | Y | Tri | | OI-02 | Rests on four conditions (OI-02). The 2027 asset threshold was not published on 2026-12-04. |
| `offers_differential_rates` | true | Bool | | P-4 | |
| `ecoa_agency_name_address` | Farm Credit Administration, Office of Congressional and Public Affairs, 1501 Farm Credit Drive, McLean, VA 22102-5090 | Text | | OI-13 | |
| `internal_hold_limit_pct` | 10 | Decimal | percent of the lending limit base | P-9 | Project choice. No published example found. A warning only; the legal limit is `lending_limit_pct`. |
| `prompt_decision_notice_days` | 30 | Int | calendar days | OI-03a | |
| `flood_notice_lead_days` | 10 | Int | calendar days | OI-03b | |
| `regime_c_notice_days` | 30 | Int | calendar days | OI-03c | |
| `incomplete_cure_days` | 30 | Int | calendar days | OI-03d | No agency gives a number. |
| `deadline_warning_lead_days` | 5 | Int | calendar days | P-10 | Project choice. An internal warning, not a legal matter. |
| `stock_requirement_pct` | 2.0 | Decimal | percent of the loan amount | P-1 | |
| `stock_requirement_cap` | 1000.00 | Money | USD | P-1 | The requirement is the lesser of the percent and this amount. |
| `eir_allocation_method` | pro_rata_by_principal | Code | | OI-06 | No published example found. |
| `qualified_mortgage_lending` | true | Bool | | OI-08 | Small-creditor portfolio qualified mortgages. |
| `flood_cap_at_insurable_value` | true | Bool | | OI-05 | |
| `reduced_approval_is_adverse` | true | Bool | | OI-12 | |
| `business_day_rule_reg_b_appraisal` | BD-G | Code | | OI-04 | The general business day: Monday to Friday, without the observed federal holidays and the days in `office_closed.csv`. Saturday does not count. |
| `retention_policy_years_after_payoff` | 7 | Int | years | OI-14 | Project choice. No published example found. |
| `rural_home_loans_outstanding` | 83500000.00 | Money | USD | P-11 | Invented: 5 percent of `outstanding_loans_prior_fye`, well under the 15 percent cap of 12 CFR 613.3030. No published figure was looked for. |
| `chartered_territory` | territory.csv | Set | | P-2 | Table 1.3. |

If the type or the unit of a row does not agree with the design or with `scripts/check_parameters.py`, the design and the check decide the form. The value stays.

Regulatory parameters come from specification section 1.2. The research confirmed these values against a current source; cite the source of Part 2 for them in addition to the specification:

| Parameter | Value | Decision |
| --- | --- | --- |
| `hmda_closed_end_threshold` | 25 | P-6 (d) |
| `hmda_open_end_threshold` | 200 | P-6 (d) |
| `ybs_young_max_age` | 35 | P-5 |
| `ybs_beginning_max_years` | 10 | P-5 |
| `ybs_small_max_income` | 350000.00 | P-5 |
| `review_request_days` | 30 | P-7 |
| `committee_meeting_notice_days` | 15 | P-7 |

`lending_limit_pct` (15 percent, 12 CFR 614.4353 in the specification): the research did not fetch that section. Use the value of the specification, and list it under `review_needed`.

### 1.3 Chartered territory (`territory.csv`)

The codes are from the U.S. Census Bureau list of county codes, 2020 (https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt, read on 2026-12-04). A county that is not in the table is outside the territory. For a scenario that needs a place outside the territory, use Linn County (19113) or Johnson County (19103).

| `county_fips` | County | State |
| --- | --- | --- |
| 19151 | Pocahontas County | IA |
| 19091 | Humboldt County | IA |
| 19197 | Wright County | IA |
| 19069 | Franklin County | IA |
| 19023 | Butler County | IA |
| 19025 | Calhoun County | IA |
| 19187 | Webster County | IA |
| 19079 | Hamilton County | IA |
| 19083 | Hardin County | IA |
| 19075 | Grundy County | IA |
| 19073 | Greene County | IA |
| 19015 | Boone County | IA |
| 19169 | Story County | IA |
| 19127 | Marshall County | IA |
| 19171 | Tama County | IA |
| 19077 | Guthrie County | IA |
| 19049 | Dallas County | IA |
| 19153 | Polk County | IA |
| 19099 | Jasper County | IA |
| 19157 | Poweshiek County | IA |
| 19001 | Adair County | IA |
| 19121 | Madison County | IA |
| 19181 | Warren County | IA |
| 19125 | Marion County | IA |
| 19123 | Mahaska County | IA |

### 1.4 Annual tables (`annual_tables.csv`)

| Table | Year | Key | Value | Decision | Note |
| --- | --- | --- | --- | --- | --- |
| `conforming_limit` | 2026 | `baseline_1_unit` | 832750.00 | P-6 (a) | Worked back from the 2027 release ($855,400 less the stated increase of $22,650). The 2026 release was not read. |
| `conforming_limit` | 2027 | `baseline_1_unit` | 855400.00 | P-6 (a) | |
| `hpml_appraisal_exemption` | 2026 | `amount` | 34200.00 | P-6 (b) | |
| `hpml_appraisal_exemption` | 2027 | `amount` | 35500.00 | P-6 (b) | |
| `nfip_limit` | 2026 and 2027 | `residential_1_4_building` | 250000.00 | P-6 (c) | The limit is not adjusted each year. The same value for the two years. |
| `nfip_limit` | 2026 and 2027 | `other_residential_building` | 500000.00 | P-6 (c) | |
| `nfip_limit` | 2026 and 2027 | `non_residential_building` | 500000.00 | P-6 (c) | |

No figure for 2028 was published on 2026-12-04. Do not write a row for 2028.

### 1.5 Federal legal public holidays (`holidays.csv`)

The list of holidays is 5 U.S.C. 6103(a) (P-6 (e)). The dates for 2027 agree with the list of the Office of Personnel Management that the research read. The dates for 2026 and 2028 are calculated from the same rule; they were not read from a published list. `Observed` is the Friday before when the holiday is a Saturday, and the Monday after when it is a Sunday.

| `date` | Day | `name` | `observed_date` |
| --- | --- | --- | --- |
| 2026-01-01 | Thu | New Year's Day | 2026-01-01 |
| 2026-01-19 | Mon | Birthday of Martin Luther King, Jr. | 2026-01-19 |
| 2026-02-16 | Mon | Washington's Birthday | 2026-02-16 |
| 2026-05-25 | Mon | Memorial Day | 2026-05-25 |
| 2026-06-19 | Fri | Juneteenth National Independence Day | 2026-06-19 |
| 2026-07-04 | Sat | Independence Day | 2026-07-03 |
| 2026-09-07 | Mon | Labor Day | 2026-09-07 |
| 2026-10-12 | Mon | Columbus Day | 2026-10-12 |
| 2026-11-11 | Wed | Veterans Day | 2026-11-11 |
| 2026-11-26 | Thu | Thanksgiving Day | 2026-11-26 |
| 2026-12-25 | Fri | Christmas Day | 2026-12-25 |
| 2027-01-01 | Fri | New Year's Day | 2027-01-01 |
| 2027-01-18 | Mon | Birthday of Martin Luther King, Jr. | 2027-01-18 |
| 2027-02-15 | Mon | Washington's Birthday | 2027-02-15 |
| 2027-05-31 | Mon | Memorial Day | 2027-05-31 |
| 2027-06-19 | Sat | Juneteenth National Independence Day | 2027-06-18 |
| 2027-07-04 | Sun | Independence Day | 2027-07-05 |
| 2027-09-06 | Mon | Labor Day | 2027-09-06 |
| 2027-10-11 | Mon | Columbus Day | 2027-10-11 |
| 2027-11-11 | Thu | Veterans Day | 2027-11-11 |
| 2027-11-25 | Thu | Thanksgiving Day | 2027-11-25 |
| 2027-12-25 | Sat | Christmas Day | 2027-12-24 |
| 2028-01-01 | Sat | New Year's Day | 2027-12-31 |
| 2028-01-17 | Mon | Birthday of Martin Luther King, Jr. | 2028-01-17 |
| 2028-02-21 | Mon | Washington's Birthday | 2028-02-21 |
| 2028-05-29 | Mon | Memorial Day | 2028-05-29 |
| 2028-06-19 | Mon | Juneteenth National Independence Day | 2028-06-19 |
| 2028-07-04 | Tue | Independence Day | 2028-07-04 |
| 2028-09-04 | Mon | Labor Day | 2028-09-04 |
| 2028-10-09 | Mon | Columbus Day | 2028-10-09 |
| 2028-11-11 | Sat | Veterans Day | 2028-11-10 |
| 2028-11-23 | Thu | Thanksgiving Day | 2028-11-23 |
| 2028-12-25 | Mon | Christmas Day | 2028-12-25 |

The observed date of New Year's Day 2028 is in 2027. Keep that row with the year 2028 rows: the year of a row is the year of `date`.

### 1.6 Sample rate table (`apor.csv`)

The average prime offer rate table of the proof of concept is sample data, not a copy of a published table. It must hold one row for a fixed rate with a term of 30 years, a rate of 6.550 and a table date of 2027-03-01: acceptance test AT-08 of the specification uses that rate. Add a small number of other rows (other terms, an adjustable rate) with invented rates near it. A real institution loads the weekly tables that the FFIEC publishes.

### 1.7 Project choices with no research (decisions P-0, P-9 to P-12, OI-09 to OI-11)

| ID | Question | Working answer | Basis |
| --- | --- | --- | --- |
| P-0 | What is the institution? | The fictional institution of table 1.1. | Invented for the demonstration. No published example applies. |
| P-9 | Does the institution have an internal hold limit below the legal lending limit? | Yes: a warning at 10 percent of the lending limit base. | Project choice. No published example found. |
| P-10 | How many days before a legal deadline does the system raise a warning? | 5 calendar days. | Project choice. No published example found. |
| P-11 | What is the amount of rural home loans outstanding? | $83,500,000. | Invented. No published example was looked for. |
| P-12 | What is the legal entity identifier of the institution? | An invented text that is not a valid identifier. | A real identifier belongs to a real institution. No published example applies. |
| OI-09 | Confirmation of each item that the specification marks **[U]** | The proof of concept uses the values of this record for the annual thresholds, the lending limit base and the YBS tests (P-3, P-5, P-6). For the other items (the content of the FCRA notice, the exception of 12 CFR 1022.74, the HMDA code values, the content of the Loan Estimate and the Closing Disclosure, E-SIGN consent) it builds the text of the specification as it is. Compliance confirms each one before sign-off. | No research was done on these items. No published example was looked for. |
| OI-10 | Which of the regimes that the specification set aside apply? | None is built: OFAC screening, the SAFE Act, RESPA servicing and escrow, the Military Lending Act, the SCRA and state law stay out of scope. Counsel confirms which apply. | Specification, "Scope limitations". No research was done. |
| OI-11 | CECL and Call Report data dictionaries | The attributes exist in the catalog. No report is built. The reporting specifications of the funding bank and of the FCA are needed. | Specification Part III. No research was done. |

For each row of this table the `basis` in `decisions.csv` contains the words "no published example", and the source columns are empty.

## Part 2: The research

"I" in this part is the researcher. The IDs `OI-` are the IDs of specification Part III. The IDs `P-` are profile items that the research added.

## Legal interpretation

### OI-01 (KEY) Is an FCS association a HMDA (Regulation C) "financial institution"?
- **Working answer adopted:** Yes for closed-end loans. No for open-end lines. The fictional ACA reports through the subsidiary that originates its home loans (its FLCA). It files with the CFPB HMDA Platform under federal agency code 7 (HUD, the "other mortgage lending situations" agency). Volume is modelled on Farm Credit of the Virginias, ACA: 242 LAR records for 2024, 137 of them originations, 241 closed-end and 1 open-end. Loans used primarily for agricultural purposes are excluded from the LAR under 1003.3(c)(9).
- **Basis:** An FCS association is not a bank, savings association or credit union. So it is tested as a "nondepository financial institution", that is a for-profit mortgage-lending institution, under 1003.2(g)(2). Real associations clearly meet the 25 closed-end test, and they appear in the FFIEC filer list. FCA itself told System institutions in 2005 that they are covered. The FFIEC filer data does not show any association reaching 200 open-end lines. Treating the ACA as a reporter is also the more restrictive reading.
- **Real examples:**
  - FFIEC / CFPB HMDA Platform, 2024 filer list, https://ffiec.cfpb.gov/v2/data-browser-api/view/filers?years=2024. Accessed 2026-12-04, activity year 2024. The FCS filers I found, with 2024 LAR record counts:
    - Farm Credit Mid-America: 5,902
    - Compeer Financial, FLCA: 2,045
    - AgFirst Farm Credit Bank: 1,300
    - GreenStone Farm Credit Services, FLCA: 1,192 (plus GreenStone, ACA: 26)
    - AgWest Farm Credit, FLCA: 761
    - Farm Credit East, ACA: 637
    - Horizon Farm Credit, ACA: 566
    - AgSouth Farm Credit, ACA: 351
    - AgCarolina Farm Credit, FLCA: 253
    - Farm Credit of the Virginias, ACA: 242
    - Farm Credit Services of Western Arkansas, ACA: 208
    - AgCountry Farm Credit Services, FLCA: 207
    - AgGeorgia Farm Credit, ACA: 194
    - FCS Financial, FLCA: 171
    - First South Farm Credit, ACA: 101
    - AgHeritage Farm Credit Services, ACA: 72
    - Colonial Farm Credit, ACA: 61
    - Southwest Georgia Farm Credit, ACA: 5

    The 2023 list is similar. These are data records, not quotes.
  - FFIEC / CFPB HMDA Platform, institution record for Farm Credit of the Virginias, 2024, https://ffiec.cfpb.gov/v2/public/institutions/5493002RKLPCGAVLNC16/year/2024. Accessed 2026-12-04. Record text: `"agency":7 ... "respondent":{"name":"FARM CREDIT OF THE VIRGINIAS","state":"VA","city":"STAUNTON"} ... "hmdaFiler":true`. The same `"agency":7` appears for Compeer Financial (LEI 549300EWFHPBZH38K695) and AgSouth Farm Credit (LEI 549300LG73ZJO2VYV440).
  - FFIEC HMDA Data Browser, 2024 LAR for LEI 5493002RKLPCGAVLNC16, https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?years=2024&leis=5493002RKLPCGAVLNC16. Accessed 2026-12-04. Counts I tabulated from the file:
    - Open-end flag: 241 records with `open-end_line_of_credit=2` (not open-end), 1 record with `=1`.
    - Action taken: 137 with `action_taken=1` (originated), 50 denied, 49 withdrawn.
    - Business or commercial purpose: 9 records flagged.
  - FFIEC, *A Guide to HMDA Reporting: Getting It Right!* (2024 edition, effective 2024-01-01), https://www.federalreserve.gov/supervisionreg/caletters/CA%2024-3%20attachment.pdf. Accessed 2026-12-04. Appendix J lists agencies: "U.S. Department of Housing and Urban Development / For other mortgage lending situations". On thresholds: "An institution that originated at least 25 closed-end mortgage loans in each of the two preceding calendar years, or originated at least 200 open-end lines of credit in each of the two preceding calendar years meets or exceeds the loan-volume threshold."
  - FCA, Informational Memorandum "Regulation C, Home Mortgage Disclosure Act – Reporting Requirements" (April 13, 2005), https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/102/IM-HomeMortgageDisclosureActReportingRequirements.pdf. Accessed 2026-12-04. Quote: "Financial institutions, including FCS institutions, are required to collect and report data". This memo predates the 2015 Regulation C rewrite.
  - CFPB, Regulation C 1003.2(g)(2) (current), https://www.consumerfinance.gov/rules-policy/regulations/1003/2/. Accessed 2026-12-04. Quote: "Nondepository financial institution means a for-profit mortgage-lending institution (other than a bank, savings association, or credit union) that: (i) On the preceding December 31, had a home or branch office in an MSA".
  - CFPB, Regulation C 1003.3(c)(9) and comment 3(c)(9)-1, https://www.consumerfinance.gov/rules-policy/regulations/1003/3/. Accessed 2026-12-04. Quote: "A closed-end mortgage loan or open-end line of credit used primarily for agricultural purposes" (excluded). The comment adds: "secured by a dwelling that is located on real property that is used primarily for agricultural purposes ( e.g., a farm)".
- **Confidence:** High that associations report closed-end loans. Medium on the agency code, because the code comes from the API data and no written FFIEC rule assigning FCS to HUD was found. Counsel should confirm:
  - which legal entity (ACA, FLCA or PCA) is the reporter;
  - the "for-profit" status of a cooperative;
  - that the MSA location test is met.

### OI-04 Which "business day" governs the 3-business-day periods in Reg B 1002.14 and Reg Z 1026.35(c)?
- **Working answer adopted:**
  - **Reg Z 1026.35(c)(6)(ii) (HPML appraisal copy):** use the *general* Reg Z definition, meaning days the creditor's offices are open for substantially all business functions. Section 1026.35(c) is not on the list of sections that use the "precise" definition.
  - **Reg B 1002.14 (ECOA valuations):** Regulation B has no definition. Adopt the same general definition, Monday to Friday excluding federal holidays, and do not count Saturdays. Not counting Saturdays is the more conservative choice because it gives more lead time.
  - **Calendar parameter:** make `business_day_definition` configurable. Keep a separate "precise" calendar (all days except Sundays and 5 U.S.C. 6103(a) holidays) for the TRID and rescission rules.
- **Basis:** Reg Z 1026.2(a)(6) and comment 2(a)(6)-2. The CFPB factsheet says the ECOA valuations rule has no definition and the creditor may use a reasonable one.
- **Real examples:**
  - CFPB, Regulation Z 1026.2(a)(6), https://www.consumerfinance.gov/rules-policy/regulations/1026/2/. Accessed 2026-12-04. Quote: "Business day means a day on which the creditor's offices are open to the public for carrying on substantially all of its business functions."
  - CFPB, Reg Z comment 2(a)(6)-2, https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-2/. Accessed 2026-12-04. Quote: "When one of these holidays (July 4, for example) falls on a Saturday, Federal offices and other entities might observe the holiday on the preceding Friday (July 3). In cases where the more precise rule applies, the observed holiday (in the example, July 3) is a business day."
  - CFPB, "ECOA Valuations Rule: Delivery of appraisals" factsheet (Compliance Aid), https://files.consumerfinance.gov/f/documents/cfpb_ecoa-valuation_delivery-of-appraisals-factsheet.pdf. Accessed 2026-12-04. Quote: "The Rule does not provide a definition of 'business days' ... For other loans, you can apply your own reasonable definition, which may include counting Saturdays". Its examples state: "Saturday is not counted as a business day."
  - CFPB, Reg Z comment 35(c)(6)(ii)-1, https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-35/. Accessed 2026-12-04. Quote: "Delivery occurs three business days after mailing or delivering the copies to the last-known address of the applicant, or when evidence indicates actual receipt".
- **Confidence:** Medium-high. Compliance should confirm which days the association treats as "open for substantially all business functions".

### OI-07 How to document "primary purpose" of a mixed-use loan (farm with a home)
- **Working answer adopted:** At application, record:
  - the four Reg Z comment 3(a)-3 factors (relationship to the borrower's occupation, degree of personal management, ratio of income from the property to total income, size of the transaction);
  - the borrower's written statement of purpose;
  - the share of the purchase price or appraised value attributable to the homestead versus agricultural land and improvements.

  Classify the loan as agricultural-purpose (TILA/RESPA and HMDA exempt) when the property is used primarily for agricultural purposes. Store the classification, the inputs and the decision maker in the origination snapshot. Where the purpose is genuinely doubtful, give TILA disclosures anyway. Comment 3(a)-1 says this does not decide coverage.
- **Basis:**
  - Reg Z comment 3(a)-8 expressly covers "the purchase of a farm with a homestead".
  - Reg C comment 3(c)(9)-1 lets an institution use "any reasonable standard" for primary use.
  - FCA's 2005 HMDA memo says farm loans with a dwelling are not reportable.
  - No FCA-specific documentation standard was found.
- **Real examples:**
  - CFPB, Reg Z comment 3(a)-8, https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-3/. Accessed 2026-12-04. Quote: "The exemption also applies to a transaction involving real property that includes a dwelling (for example, the purchase of a farm with a homestead) if the transaction is primarily for agricultural purposes."
  - Same page, comment 3(a)-3. Quote: "The ratio of income from the acquisition to the total income of the borrower. The higher the ratio, the more likely it is to be business purpose." A further factor: "The borrower's statement of purpose for the loan."
  - Same page, comment 3(a)-1. Quote: "If some question exists as to the primary purpose for a credit extension, the creditor is, of course, free to make the disclosures".
  - CFPB, Reg C comment 3(c)(9)-1, https://www.consumerfinance.gov/rules-policy/regulations/1003/3/. Accessed 2026-12-04. Quote: "An institution may use any reasonable standard to determine the primary use of the property. An institution may select the standard to apply on a case-by-case basis."
  - FCA IM (April 13, 2005), URL as in OI-01. Accessed 2026-12-04. Quote: "a farm loan – that is, a loan to purchase property primarily for agricultural purposes – is not a home purchase loan even if the property includes a dwelling."
- **Confidence:** Medium. No published FCS documentation template was found. Compliance should approve the factor worksheet and any numeric rule of thumb (for example, homestead value share).

### OI-08 Do FCS associations make QMs / how is ATR handled?
- **Working answer adopted:** The fictional ACA treats every consumer-purpose, dwelling-secured closed-end rural home loan (made under 12 CFR 613.3030) as subject to ability-to-repay under 1026.43. It holds them in portfolio and originates them as **small-creditor portfolio QMs** under 1026.43(e)(5), provided it meets the small-creditor tests (assets below the annual threshold, $2.785 billion for 2026). It falls back to General QM, or documented non-QM ATR, when it does not. Agricultural-purpose loans are exempt from Reg Z.
- **Basis:** FCA's own memos tell System institutions how the small-creditor QM thresholds apply to them. No association states its QM policy publicly.
- **Real examples:**
  - FCA, IM "Increase in HMDA reporting thresholds ... 2020 threshold adjustment for escrow requirements" (May 14, 2020), https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/266/HMDAThresholdsMortgageTransferComplianceGuidanceInfoMemo.pdf. Accessed 2026-12-04. Quote: "The adjustment also increases the asset-size threshold for System institutions making small-creditor portfolio and balloon-payment qualified mortgages."
  - FCA, IM "Ability-to-Repay and Qualified Mortgage Standards Under the Truth in Lending Act (Regulation Z)" (March 8, 2013), https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/15/IM-ATRQM_RegZ_08March2013.pdf. Accessed 2026-12-04. Addressed to "All Farm Credit System Institutions". Quote: "The prohibition on balloon payments does not apply to loans made by smaller creditors in rural or underserved areas."
  - FCA, IM (May 27, 2021), "Guidance for serving consumers with limited English proficiency, ability-to-repay/qualified mortgage rule ...", https://ww3.fca.gov/readingrm/infomemo/Lists/InformationMemorandums/Attachments/280/LimitedEngProficiency-ATRQM-FDCPA-AnnualThresholdAdjustmentsInfoMemo.pdf. Accessed 2026-12-04. Quote: "Increased the asset-size threshold for System institutions making small-creditor portfolio and balloon-payment qualified mortgages."
- **Confidence:** Medium. Compliance must confirm:
  - the small-creditor status of the ACA and its affiliates, using the combined assets of the ACA, FLCA and PCA;
  - whether loans are ever sold, for example through Farmer Mac. Sales affect the portfolio-QM conditions.

### OI-12 Is approval of less than the requested amount an "adverse credit decision" and a Reg B counteroffer?
- **Working answer adopted:** Yes on both counts. Approval of a smaller amount is an FCA adverse credit decision. It triggers the 617.7300 notice, with specific reasons and the right to Credit Review Committee review within 30 days. It is also a Reg B counteroffer, which becomes adverse action unless the applicant uses or expressly accepts the credit offered. Send one combined notice: counteroffer, Reg B adverse action content, and FCA CRC rights. Under Reg B no second notice is then needed if the applicant rejects the offer.
- **Basis:** The texts of the regulations are explicit.
- **Real examples:**
  - FCA, 12 CFR 617.7000, definition of "Adverse credit decision" (via LII), https://www.law.cornell.edu/cfr/text/12/617.7000. Accessed 2026-12-04. Quote: "(2) Approves a loan in an amount less than the applicant requested".
  - FCA, Borrower rights FAQ 11 (page updated March 05, 2026), https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights. Accessed 2026-12-04. Quote: "A qualified lender is required to notify an applicant as soon as possible if his or her loan application was denied or approved for less than the amount requested."
  - FCA, Examination Manual EM-33.2 "Borrower Rights" (published 11/15/2017), https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/33.2.pdf. Accessed 2026-12-04. Quote: "When the decision is adverse to the applicant (e.g., credit denial or approval of an amount less than requested), institutions must provide the applicant the specific reasons for the decision."
  - CFPB, Reg B 1002.2(c)(1)(i), https://www.consumerfinance.gov/rules-policy/regulations/1002/2/. Accessed 2026-12-04. Quote: "A refusal to grant credit in substantially the amount or on substantially the terms requested in an application unless the creditor makes a counteroffer ... and the applicant uses or expressly accepts the credit offered".
  - CFPB, Reg B comment 9(a)(1)-6, https://www.consumerfinance.gov/rules-policy/regulations/1002/interp-9/. Accessed 2026-12-04. Quote: "A creditor that gives the applicant a combined counteroffer and adverse action notice that complies with § 1002.9(a)(2) need not send a second adverse action notice if the applicant does not accept the counteroffer."
  - No real association notice text mentioning a reduced amount was found online.
- **Confidence:** High.

### OI-05 Is required flood insurance capped at insurable value; how is it allocated across buildings?
- **Working answer adopted:** Yes, it is capped. Required coverage is the lesser of:
  - the outstanding principal balance; or
  - the NFIP maximum, which is itself the lesser of the per-building NFIP limit for the type of structure and the building's insurable value. Insurable value is about 100% of replacement cost value.

  With several buildings in an SFHA, compute the requirement building by building, sum it, and cap the total at the loan balance. The total may then be allocated among buildings in varying amounts, as long as every SFHA building has some coverage. Contents securing the loan are treated the same way.
- **Basis:** The 2022 Interagency Q&As, issued jointly with FCA, Amount 2, 6 and 7, and Other Security Interests 7.
- **Real examples:**
  - OCC, Federal Reserve, FDIC, FCA and NCUA, *Loans in Areas Having Special Flood Hazards; Interagency Questions and Answers Regarding Flood Insurance*, 87 FR 32826 (May 31, 2022), https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm. Accessed 2026-12-04. The Q&As cite 12 CFR 614.4930 (FCA) throughout.
    - Q&A Amount 2. Quote: "The insurable value of the building may generally be the same as 100 percent Replacement Cost Value (RCV), which is the cost to replace the building with the same kind of material and construction without deduction for depreciation."
    - Q&A Amount 6. Quote: "The lender must determine the amount of insurance required on each building and add these individual amounts together." And: "The amount of total required flood insurance can be allocated among the secured buildings in varying amounts, but all buildings in an SFHA must be covered".
    - Q&A Amount 7. Quote: "If the insurable value of a building ... is less than the outstanding principal balance of the loan, must a lender require the borrower to obtain flood insurance up to the balance of the loan? No."
- **Confidence:** High. Compliance should choose the method used to set insurable value: cost-approach appraisal, the hazard policy figure, or the RCV on the declarations page.

---

## Facts about the institution

### OI-02 Small-creditor exemption from HPML escrow
- **Working answer adopted:** The fictional ACA qualifies, if it meets all of these:
  - combined assets of the ACA and its affiliates under **$2.785 billion** at 2025-12-31 (2026 threshold);
  - no more than 2,000 first-lien covered transactions sold or transferred, with affiliates;
  - at least one first-lien covered loan in a rural or underserved county in the preceding year;
  - neither it nor an affiliate maintains escrow accounts, apart from the regulatory exceptions.

  A $1.7 billion association modelled on AgGeorgia passes the asset test. No 2027 escrow threshold had been published as of 2026-12-04; it is normally published in late December or January. The $12.485 billion "insured depository institution" exemption does not apply, because an ACA is not an insured depository.
- **Basis:** 1026.35(b)(2)(iii). FCA told System institutions this exemption can apply to them.
- **Real examples:**
  - CFPB, Final rule "Truth in Lending Act (Regulation Z) Adjustment to Asset-Size Exemption Threshold", 91 FR (Jan. 7, 2026), https://www.govinfo.gov/content/pkg/FR-2026-01-07/pdf/2026-00085.pdf. Accessed 2026-12-04. Quote: "As a result, the exemption threshold is increased to $2.785 billion for 2026." The rule also carries the exemption into 2027 "with applications received before April 1, 2027".
  - CFPB, Reg Z 1026.35(b)(2)(iii)–(iv), https://www.consumerfinance.gov/rules-policy/regulations/1026/35/. Accessed 2026-12-04. Quotes: "extended no more than 2,000 covered transactions"; "Neither the creditor nor its affiliate maintains an escrow account"; underserved means "a county in which no more than two creditors extended covered transactions" five or more times.
  - FCA IM (May 14, 2020), URL as in OI-08. Accessed 2026-12-04. Quote: "if a Farm Credit System (System) institution had assets of less than $2.202 billion as of December 31, 2019, and met certain other requirements, it is exempt from the escrow requirement".
  - AgGeorgia Farm Credit, ACA, *2025 Annual Report*, https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf. Accessed 2026-12-04. Total assets were $1,743,897 thousand at 2025-12-31 (financial table, not a quote).
- **Confidence:** Medium-high. Compliance should confirm rural or underserved status using the CFPB county list or tool, and that no escrow accounts are held.

### OI-13 (KEY) Which agency does a real ACA name in its ECOA notice?
- **Working answer adopted:** Name the Farm Credit Administration. Use this address block:

  > Farm Credit Administration, Office of Congressional and Public Affairs, 1501 Farm Credit Drive, McLean, VA 22102-5090, 703-883-4056

  This matches real FCS ECOA notices, and the street address matches Regulation B Appendix A.
- **Basis:** Reg B Appendix A item for Farm Credit System institutions. Two real FCS institutions publish this exact block.
- **Real examples:**
  - Capital Farm Credit, ACA, "Equal Credit Opportunity Lender" page (footer © 2026), https://www.capitalfarmcredit.com/equal-credit-opportunity-lender/. Accessed 2026-12-04. Quote: "If you believe you have been discriminated against, you should send a complaint to: Farm Credit Administration Office of Congressional and Public Affairs 1501 Farm Credit Drive McLean, VA 22102-5090 703-883-4056, 703-883-4444 (TDD)".
  - AgFirst Farm Credit Bank, "Equal Credit Opportunity" page (footer © 2026), https://agfirst.com/equal-credit-opportunity. Accessed 2026-12-04. Quote: "IF YOU BELIEVE YOU HAVE BEEN DISCRIMINATED AGAINST, YOU SHOULD SEND A COMPLAINT TO: Farm Credit Administration Office of Congressional and Public Affairs 1501 Farm Credit Drive McLean, Virginia 22102-5090 703-883-4056".
  - CFPB, Regulation B Appendix A (current version), https://www.consumerfinance.gov/rules-policy/regulations/1002/a/. Accessed 2026-12-04. Item 8, covering Federal Land Banks, Federal Land Bank Associations, Federal Intermediate Credit Banks and Production Credit Associations. Quote: "Farm Credit Administration, 1501 Farm Credit Drive, McLean, VA 22102-5090."
- **Confidence:** High. Compliance should note that Capital Farm Credit's text uses the older pre-1976-amendments wording. Use the current 1002.9(b)(1) wording, as AgFirst does.

---

## Choices the regulations leave to the institution

### OI-03a (KEY) "Prompt" written notice of credit decision (12 CFR 617.7300)
- **Working answer adopted:** Send written notice within **30 calendar days** after the application is complete. This aligns with Reg B 1002.9(a)(1)(i). Set an internal service target of 15 days, and send adverse notices by certified mail (FCA FAQs 10 and 33). For restructuring denials, the regulatory limit is 15 days after negotiations end. That is out of scope for origination, but keep it as a parameter.
- **Basis:** FCA's examination manual reads "prompt" as "within 30 days per the Equal Credit Opportunity Act".
- **Real examples:**
  - FCA, EM-33.2 "Borrower Rights" (published 11/15/2017), https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/33.2.pdf. Accessed 2026-12-04. Quote: "FCA Regulation 617.7300 requires written notification to applicants of the decision on their loan application as quickly as possible (within 30 days per the Equal Credit Opportunity Act (ECOA) rules)."
  - FCA, 12 CFR 617.7300 (via LII), https://www.law.cornell.edu/cfr/text/12/617.7300. Accessed 2026-12-04. The rule requires a decision "as quickly as possible" and "must provide prompt written notice of its decision to the applicant."
  - FCA, Borrower rights FAQ 10 and 33 (updated March 05, 2026), https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights. Accessed 2026-12-04. Quote: "FCA encourages qualified lenders to send adverse credit decisions by certified mail."
  - CFPB, Reg B 1002.9(a)(1)(i), https://www.consumerfinance.gov/rules-policy/regulations/1002/9/. Accessed 2026-12-04. Quote: "30 days after receiving a completed application concerning the creditor's approval of, counteroffer to, or adverse action on the application".
- **Confidence:** High.

### OI-03b "Reasonable time" before closing for the special flood hazard notice (12 CFR 614.4955(c))
- **Working answer adopted:** **10 calendar days** before closing is the default. Allow a shorter period only with a documented reason, for example a revised determination received late, in which case the closing may be delayed.
- **Real examples:**
  - Interagency Q&A Notice 2, 87 FR 32826 (May 31, 2022), https://www.govinfo.gov/content/pkg/FR-2022-05-31/html/2022-10414.htm. Accessed 2026-12-04. The Q&A cites 12 CFR 614.4955(c) (FCA). Quote: "What constitutes 'reasonable' notice will necessarily vary according to the circumstances of particular transactions. ... The Agencies generally regard 10 calendar days as a 'reasonable' time interval."
  - Same document, preamble. A commenter noted "the ten-day period appears to be a well-established and generally accepted time period."
- **Confidence:** High.

### OI-03c "Reasonable time" to notify a business applicant with revenue over $1 million (1002.9(a)(3)(ii))
- **Working answer adopted:** **30 days** after the application is complete, the same as consumer credit. The commentary deems this reasonable in every case. Use the written notice path for all applicants, which comment 9(a)(3)-4 permits, so the system has a single rule.
- **Real examples:**
  - CFPB, Reg B comment 9(a)(3)-5, https://www.consumerfinance.gov/rules-policy/regulations/1002/interp-9/. Accessed 2026-12-04. Quote: "Notice provided in accordance with the timing requirements of § 1002.9(a)(1) is deemed reasonable in all instances."
  - Same page, comment 9(a)(3)-4. Quote: "creditors may elect to treat all business credit the same (irrespective of revenue size) by providing notice in accordance with § 1002.9(a)(3)(i)."
- **Confidence:** High.

### OI-03d Time allowed to supply missing information after a notice of incompleteness (1002.9(c)(2))
- **Working answer adopted:** **30 calendar days** from the date of the notice. The notice states a specific calendar date, as in CFPB Sample Form C-6. If the applicant responds late, the ACA may require a new application. No agency gives a number, so this is a reasoned default. It mirrors the 30-day decision clock and is common practice. No published agency or FCS example with a number was found.
- **Real examples:**
  - CFPB, Reg B 1002.9(c)(2), https://www.consumerfinance.gov/rules-policy/regulations/1002/9/. Accessed 2026-12-04. Quote: "designating a reasonable period of time for the applicant to provide the information, and informing the applicant that failure to provide the information requested will result in no further consideration".
  - CFPB, Regulation B Sample Form C-6, "Notice of Incomplete Application" (April 2022), https://files.consumerfinance.gov/f/documents/cfpb-reg-b-appx-c-6_sample-form.pdf. Accessed 2026-12-04. Quote: "We need to receive this information by _____ (date). If we do not receive it by that date, we will regrettably be unable to give further consideration to your credit request."
  - CFPB, Reg B comment 9(c)(2)-1, https://www.consumerfinance.gov/rules-policy/regulations/1002/interp-9/. Accessed 2026-12-04. Quote: "the creditor may require the applicant to make a new application."
  - FCA EM-33.2 (URL above). It notes that "FCA Regulation 614.4200(a)(3) and ECOA also discuss the need to provide written notice when an application is incomplete".
- **Confidence:** Medium. Compliance should pick the number.

### OI-06 Allocating borrower stock and origination charges among several loans closed together (12 CFR 617.7125)
- **Working answer adopted:**
  - **Stock cost:** allocate pro rata by principal amount across all loans closed together that require stock. This follows the model of Farm Credit East, where stock is $1,000 per customer "regardless of the number of loans".
  - **Origination charges:** charges tied to one loan go to that loan; shared charges are allocated pro rata by principal.
  - **Disclosure:** compute the effective interest rate per loan by discounted cash flow.
  - **Policy record:** record the method in a board-approved policy. 617.7125(c) requires one.
- **Basis:** The regulation leaves the method to the institution's policy. No FCA guidance or association disclosure giving a specific allocation method was found.
- **Real examples:**
  - FCA, 12 CFR 617.7125 (via LII), https://www.law.cornell.edu/cfr/text/12/617.7125. Accessed 2026-12-04. Quote: "criteria on how the cost of borrower stock (or participation certificates) and loan origination charges are assigned or allocated among multiple loans obtained by a borrower simultaneously."
  - FCA, Borrower rights FAQ 64 (updated March 05, 2026), https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights. Accessed 2026-12-04. Quote: "New disclosures are required if, in the process of renewing a loan, the rates change, a new note is signed, more stock is bought, or new fees are paid."
  - Farm Credit East, ACA, *2025 Annual Report*, https://www.farmcrediteast.com/-/media/farm-credit-east/financial-highlights/2025/Farm-Credit-East-2025-Annual-Report.ashx. Accessed 2026-12-04. Quote: "The intent of this policy is for each primary customer to have one thousand dollars of stock, regardless of the number of loans or balance on those loans to that customer."
- **Confidence:** Medium. Compliance should approve the allocation method.

### OI-14 Retention periods
- **Working answer adopted:**

  | Record | Period adopted | Regulatory floor and reasoning |
  | --- | --- | --- |
  | Credit review committee files | 7 years after final disposition | 617.7315 requires a complete file but sets no period. 7 years is an institution choice. |
  | Application, decision and adverse action records | 25 months for consumer credit, 12 months for business credit (Reg B 1002.12(b)) | System default: 7 years after the application decision or loan payoff, whichever is later. |
  | Appraisal and evaluation and appraisal-exemption documentation | Life of loan plus 3 years | Reg Z floors are 3 years (ATR evidence and TRID) and 2 years (general). |
  | Underwriting and origination snapshot | Life of loan plus 7 years | Institution choice. |
  | HMDA LAR | At least 3 years | Regulation C. |
  | Flood notice receipt | For as long as the ACA owns the loan | Interagency flood Q&A. |

  The 7-year figures are institution choices; I found no FCA rule that sets them.
- **Real examples:**
  - FCA, 12 CFR 617.7315 (via LII), https://www.law.cornell.edu/cfr/text/12/617.7315. Accessed 2026-12-04. Quote: "A qualified lender must maintain a complete file of all requests for CRC reviews, including participation in state mediation programs, the minutes of each CRC meeting, and the disposition of each review by the CRC."
  - CFPB, Reg B 1002.12(b)(1), https://www.consumerfinance.gov/rules-policy/regulations/1002/12/. Accessed 2026-12-04. Quote: "For 25 months (12 months for business credit, except as provided in paragraph (b)(5) of this section ...)".
  - CFPB, Reg Z 1026.25(c)(3), https://www.consumerfinance.gov/rules-policy/regulations/1026/25/. Accessed 2026-12-04. Quote: "a creditor shall retain evidence of compliance with § 1026.43 of this regulation for three years after consummation". Section 1026.25(a) sets "two years" generally.
  - CFPB, Reg C 1003.5(a)(1)(i), https://www.consumerfinance.gov/rules-policy/regulations/1003/5/. Accessed 2026-12-04. Quote: "shall retain a copy of its annual loan/ application register ... for at least three years."
  - Interagency flood Q&A Notice 5, 87 FR 32826 (URL above). Accessed 2026-12-04. Quote: "The record of receipt provided by the borrower must be maintained for the period of time that the lender owns the loan."
- **Confidence:** Low-medium for the 7-year choices. No FCS association records-retention policy was found online. Counsel should set the schedule, taking account of state law and the statute of limitations.

---

## Institution profile facts

### P-1 (KEY) Borrower stock / participation certificate requirement
- **Working answer adopted:** The borrower must buy Class C stock (agricultural loans) or participation certificates (rural home and farm-related business loans) equal to **2 percent of the loan amount or $1,000, whichever is less**. The purchase is made at the time the loan is made. Loans designated for sale into the secondary market and sold within 180 days require no purchase. This is modelled on AgGeorgia.
- **Real examples:**
  - AgGeorgia Farm Credit, ACA, *2025 Annual Report*, Note on Members' Equity, https://www.aggeorgia.com/sites/default/files/financial-reports/57_Quarterly%20Report_4Q25.pdf. Accessed 2026-12-04, document year 2025. Quote: "The initial borrower investment, through either purchase or transfer, must be in an amount equal to 2.0 percent or $1 thousand, whichever is less."
  - Farm Credit East, ACA, *2025 Annual Report*, URL above. Accessed 2026-12-04. Quote: "the Association bylaws require that borrowers acquire capital stock or participation certificates, as a condition of borrowing, at least the lesser of $1,000 or 2% of the amount of the loan, and not more than 10% of the amount of the loan." In practice it is $1,000 per customer. This quote was reassembled from interleaved two-column PDF text; the wording is complete, but check it against the PDF.
- **Confidence:** High.

### P-2 Chartered territory
- **Working answer adopted:** The fictional territory is about 80 contiguous counties in one state. This is modelled on AgGeorgia (79 Georgia counties). A larger alternative is about 100 counties in one state, modelled on Texas Farm Credit Services.
- **Real examples:**
  - AgGeorgia Farm Credit, ACA, *2025 Annual Report*, Note 1, URL above. Accessed 2026-12-04. Quote: "provides credit and credit-related services to qualified borrowers in the counties of Baldwin, Banks, Barrow, ... Wilkinson and Worth in the state of Georgia." I counted 79 counties.
  - Texas Farm Credit Services (ACA), *Q1 2026 Financial Report*, Note 1, https://texasfarmcredit.com/wp-content/uploads/2026/05/TFC-Q1-2026-Financial-Report.pdf. Accessed 2026-12-04. Quote: "The Association serves the counties of Anderson, Angelina, Aransas, ... parts of Refugio, and the lower half of Lee in the state of Texas." I counted 99 whole counties plus 2 part-counties.
  - Farm Credit East, ACA, *2025 Annual Report*, URL above. Accessed 2026-12-04. Multi-state example. Quote: "qualified agricultural purposes in the states of Connecticut, Maine, Massachusetts, New Hampshire, New Jersey, New York, Rhode Island and Vermont."
- **Confidence:** High as a model.

### P-3 Loans outstanding and lending limit base
- **Working answer adopted:**
  - `outstanding_loans_prior_fye` = **$1,670,000,000**. This is AgGeorgia's total loans at 2025-12-31, rounded.
  - `lending_limit_base` = **$200,000,000** (see the reasoning below).

  The base figure is an estimate. AgGeorgia's members' equity was $303.8 million and its total regulatory capital ratio 16.95%, but its total-capital numerator is not stated in the annual report, and regulatory deductions (such as the investment in the funding bank) reduce total capital below equity. As a cross-check, Texas Farm Credit's total-capital numerator was $366,427,591 against $3.22 billion of loans, about 11.4%. Applying a similar ratio to $1.67 billion gives about $190–290 million. Any value in that range is defensible. The proof of concept uses **$200,000,000**, because acceptance test AT-12 of the specification uses that base.
- **Basis:** 614.4351 defines the base as total capital (tier 1 and tier 2) with adjustments, calculated monthly.
- **Real examples:**
  - FCA, 12 CFR 614.4351 (via LII), https://www.law.cornell.edu/cfr/text/12/614.4351. Accessed 2026-12-04. Quote: "An institution's lending and leasing limit base is composed of the total capital (tier 1 and tier 2) of the institution, as defined in § 628.2 of this chapter, with adjustments applicable to the institution provided for in § 628.22". Also: "The lending limit base will be calculated on a monthly basis as of the preceding month end."
  - AgGeorgia Farm Credit, ACA, *2025 Annual Report*, URL above. Accessed 2026-12-04. Financial tables, not quotes:
    - Total loans: $1,670,047 thousand at 2025-12-31.
    - Total members' equity: $303,845 thousand.
    - Total regulatory capital ratio: 16.95%; permanent capital ratio 16.61%.
  - Texas Farm Credit Services, *Q1 2026 Financial Report*, URL above. Accessed 2026-12-04. Quote: "Total loans outstanding at March 31, 2026, including nonaccrual loans and sales contracts, were $3,309,028,433 compared to $3,221,213,104 at December 31, 2025". Its total capital ratio numerator is $366,427,591 (table).
- **Confidence:** Medium. The 15% one-borrower limit in 614.4352 was not fetched in this session, so verify it before configuring the limit percentage.

### P-4 Differential interest rate programs (12 CFR 617.7200)
- **Working answer adopted:** Yes, the fictional ACA uses risk-based (differential) pricing. Every borrower therefore receives, no later than closing, a notice of the right to request an interest-rate review. The working wording follows the regulation:

  > "You may request a review of the interest rate on your loan. On request we will review whether the proper rate was set, explain in writing the basis for the rate, and explain how your credit status may be improved to receive a lower rate."

- **Real examples:**
  - FCA, 12 CFR 617.7200 (via LII), https://www.law.cornell.edu/cfr/text/12/617.7200. Accessed 2026-12-04. Quote: "A qualified lender that offers more than one rate of interest to borrowers must notify each borrower of the right to request a review of the interest rate charged on his or her loan no later than the time of loan closing."
  - No published association notice wording was found in two searches. Association annual reports I read (AgGeorgia, Farm Credit East, Texas Farm Credit) do not reproduce it.
- **Confidence:** Medium. Compliance should approve the notice text.

### P-5 YBS definitions
- **Working answer adopted:**
  - **Young:** 35 years old or younger on the date the loan is originally made.
  - **Beginning:** 10 years or less of farming, ranching or aquatic experience on that date.
  - **Small:** normally generates less than **$350,000** in annual *gross cash farm income*, effective **January 1, 2024**. The previous test was $250,000 of gross sales.
- **Real examples:**
  - FCA, Bookletter BL-040 (Revised), "Providing sound and constructive credit to young, beginning, and small farmers..." (December 29, 2023), https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf. Accessed 2026-12-04.
    - Quote: "effective January 1, 2024, the threshold in the definition of a 'small' farmer will increase from $250,000 to $350,000 and change from measuring gross sales to gross cash farm income."
    - Quote: "Young: A farmer, rancher, or producer or harvester of aquatic products who is 35 years old or younger as of the date the loan is originally made."
  - FCA, YBS examination FAQs (page updated March 22, 2026), https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers. Accessed 2026-12-04. Quotes: "normally generating less than $350,000 in annual gross cash farm income (GCFI) from agricultural or aquatic products" and "By definition, a beginning farmer has 10 years of farming experience or less."
  - AgGeorgia Farm Credit, ACA, *2025 Annual Report*, URL above. Accessed 2026-12-04. Quote: "Small Farmer – A farmer, rancher, or producer or harvester of aquatic products who normally generates less than $350,000 in annual gross cash farm income".
- **Confidence:** High.

### P-6 Annually adjusted figures
- **(a) Conforming loan limit (one unit, baseline):** **$832,750 for 2026** and **$855,400 for 2027**.
  - FHFA, "FHFA Announces Conforming Loan Limit for 2027" (11/24/2026), https://www.fhfa.gov/news/news-release/fhfa-announces-conforming-loan-limit-for-2027. Accessed 2026-12-04. Quote: "In most of the United States, the 2027 CLL for one-unit properties will be $855,400, an increase of $22,650 from 2026."
  - The 2026 figure is derived from this release ($855,400 − $22,650). I did not fetch the 2026 release itself.
- **(b) HPML appraisal small-loan exemption:** **$34,200 for 2026** and **$35,500 for 2027**.
  - OCC/Board/CFPB, "Appraisals for Higher-Priced Mortgage Loans Exemption Threshold" (scheduled for FR 12/16/2025), https://public-inspection.federalregister.gov/2025-22875.pdf. Accessed 2026-12-04. Quote: "the exemption threshold will increase from $33,500 to $34,200, effective January 1, 2026."
  - Same agencies (scheduled for FR 2026-11-30), https://public-inspection.federalregister.gov/2026-24344.pdf. Accessed 2026-12-04. Quote: "the exemption threshold will increase from $34,200 to $35,500, effective January 1, 2027."
- **(c) NFIP maximum building coverage (Regular Program):**

  | Property type | Building | Contents |
  | --- | --- | --- |
  | Single-family | $250,000 | $100,000 (residential) |
  | 2–4 family | $250,000 | $100,000 (residential) |
  | Other residential | $500,000 | $100,000 (residential) |
  | Residential condominium | $250,000 × number of units | $100,000 (residential) |
  | Non-residential (farm buildings) | $500,000 | $500,000 |

  - FEMA, 44 CFR 61.6 (via LII), https://www.law.cornell.edu/cfr/text/44/61.6. Accessed 2026-12-04. Quotes: "Single-Family Dwelling ... $250,000"; "Other Residential Building (including Multifamily Building) ... $500,000"; "Non-Residential Building ... $500,000"; "Contents Coverage, Non-Residential Property ... $500,000".
  - The 2022 flood Q&A confirms "NFIP maximum coverage of $500,000 for a commercial building".
- **(d) HMDA thresholds:** **25 closed-end loans or 200 open-end lines** in each of the two preceding calendar years are current. The 100-loan threshold was vacated in NCRC v. CFPB on 2022-09-23. No 2026 change was found.
  - CFPB, Reg C 1003.2(g)(2)(ii), https://www.consumerfinance.gov/rules-policy/regulations/1003/2/ ("This version is the current regulation"). Accessed 2026-12-04. Quote: "originated at least 25 closed-end mortgage loans ... or ... originated at least 200 open-end lines of credit".
  - FFIEC *Getting It Right* 2024, URL above. Quote: "the United States District Court for the District of Columbia issued an order in NCRC v. CFPB that vacated the closed-end mortgage loan threshold".
- **(e) Federal legal public holidays, 5 U.S.C. 6103(a):**
  - The list is: New Year's Day (Jan 1), Birthday of Martin Luther King Jr. (3rd Mon Jan), Washington's Birthday (3rd Mon Feb), Memorial Day (last Mon May), Juneteenth (June 19), Independence Day (July 4), Labor Day (1st Mon Sep), Columbus Day (2nd Mon Oct), Veterans Day (Nov 11), Thanksgiving (4th Thu Nov), Christmas (Dec 25).
  - **2027 actual dates:** Fri Jan 1; Mon Jan 18; Mon Feb 15; Mon May 31; **Sat June 19**; **Sun July 4**; Mon Sep 6; Mon Oct 11; Thu Nov 11; Thu Nov 25; **Sat Dec 25**.
  - **2027 OPM observed dates:** Fri June 18, Mon July 5, Fri Dec 24.
  - **Rule for the system:** for the Reg Z "precise" business-day rule, the actual date is the holiday and an observed Friday is a business day (comment 2(a)(6)-2). Store both the actual and the observed dates.
  - Sources:
    - LII, 5 U.S.C. 6103, https://www.law.cornell.edu/uscode/text/5/6103. Accessed 2026-12-04. Quote: "Juneteenth National Independence Day, June 19."
    - OPM, Federal Holidays 2027, https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/#url=2027. Accessed 2026-12-04. It lists "Friday, June 18: Juneteenth National Independence Day", "Monday, July 5: Independence Day" and "Friday, December 24: Christmas Day".
- **Confidence:** High for all figures. The only exception is the 2026 conforming limit, which I derived rather than read from its own release.

### P-7 Credit review committee composition and process
- **Working answer adopted:**
  - **Members:** the CRC has three members appointed by the board. At least one is a farmer-elected (stockholder-elected) director. The loan officer or decision maker on the reviewed loan is excluded, and a majority of members must not have been involved in the decision.
  - **Requesting a review:** the applicant asks in writing within **30 days** of receiving the adverse decision (7 days for restructuring).
  - **Meeting:** the ACA gives **15 days'** advance notice of the meeting. The applicant may appear in person with counsel or a representative, or by video if the applicant agrees.
  - **Independent collateral evaluation:** the applicant may request one. The CRC provides a list of 3 approved evaluators within 30 days.
  - **Outcome:** the CRC decision is final and is sent in writing with reasons.
  - **Forms:** "Notice of Adverse Credit Decision and Right to Review", "Request for Credit Review Committee Review", "Notice of CRC Meeting" and "CRC Decision Letter". These are working names. No published association form names were found.
- **Real examples:**
  - FCA, 12 CFR 617.7305 (via LII), https://www.law.cornell.edu/cfr/text/12/617.7305. Accessed 2026-12-04. Quote: "CRC members are selected by the board of directors of each qualified lender and must include at least one of the qualified lender's farmer-elected board members."
  - FCA, 12 CFR 617.7310 (via LII), https://www.law.cornell.edu/cfr/text/12/617.7310. Accessed 2026-12-04. Quotes: "The qualified lender must inform the applicant or borrower 15 days in advance of the CRC meeting" and "The CRC must provide the applicant or borrower with a list of three independent evaluators approved by the qualified lender within 30 days of the request".
  - FCA, Borrower rights FAQ 30, 33 and 34B (updated March 05, 2026), https://www.fca.gov/bank-oversight/guidance-faqs/borrower-rights. Accessed 2026-12-04.
    - FAQ 30. Quote: "at least one farmer-board member (a.k.a. stockholder-elected director) of the direct lender institution must serve on the committee. The loan officer/decision maker may not be on the committee."
    - FAQ 33. Quote: "Applicants for agricultural loans have 30 days and applicants for loan restructuring have 7 days after receipt of an adverse credit decision to request a Credit Review Committee review".
    - FAQ 34B allows videoconference "if the applicant or borrower agrees".
  - The "majority not involved" rule comes from statute (12 U.S.C. 2202). I saw it only in a search-result summary and did not fetch the statute text, so verify it.
- **Confidence:** High on the regulatory rules. Low on committee size and form names, which are institution choices.

### P-8 Delegated lending authority
- **Working answer adopted:** A tiered DLA table keyed on **total customer attributed commitment** (not single-loan size) and on the PD/LGD risk rating. Lower limits apply to exceptions, unsecured, new-program, construction, specialized and out-of-territory loans. Above the top tier, approval goes to Loan Committee, and to the funding bank where required. Example tiers for the proof of concept, which are invented for illustration and not taken from a published FCS source:

  | Tier | Approver | Limit, acceptable risk rating | Limit, weaker rating or exception |
  | --- | --- | --- | --- |
  | 1 | Loan officer | $250k | $100k |
  | 2 | Senior lender | $1M | $500k |
  | 3 | Chief credit officer | $5M | $2M |
  | 4 | Loan committee | above $5M | above $2M |
  | 5 | Board or funding bank | Per 614.4460 / 614.4470 | Per 614.4460 / 614.4470 |

  Material modifications require reapproval.
- **Real examples:**
  - FCA, Examination Manual EM-22.3 "Credit Administration" (published 6/30/2026), https://ww3.fca.gov/readingrm/exammanual/New%20Exam%20Manual/22.3.pdf. Accessed 2026-12-04.
    - Quote: "More restrictive delegations are common for higher-risk credit actions, such as loans with less favorable risk ratings (Probability of Default or Loss Given Default) or underwriting exceptions, unsecured loans, newer lending programs".
    - Quote: "DLAs should be set based on total customer attributed commitment and not just individual loan size."
    - The manual also notes that "FCA Regulation 614.4150(e) requires the institution to maintain guidance on loan approval delegations" and points to Bookletter BL-069.
- **Confidence:** Medium for the structure. Low for the dollar figures, which are illustrative. No association has published its DLA table.

## Part 3: Not found
- **HMDA notice page:** no real association web page with a HMDA disclosure notice. Filer status was established from FFIEC data instead.
- **HMDA agency code:** no written FFIEC or FCA statement that FCS institutions file under agency code 7 (HUD). The code comes from the FFIEC institution API records only.
- **Mixed-use loans:** no FCA guidance on documenting primary purpose for farm-plus-home loans beyond the 2005 HMDA memo.
- **QM policy:** no association statement of its QM or non-QM policy.
- **Reduced-amount notice:** no association borrower-rights or adverse-action notice text mentioning a reduced amount, and no association CRC page or form names. The two ECOA pages found do not cover the CRC.
- **Interest-rate review notice:** no association wording for the 617.7200 notice.
- **Incompleteness period:** no agency number for the incompleteness response period.
- **EIR allocation method:** no FCA guidance or association disclosure stating an allocation method for stock or fees across simultaneous loans.
- **Records retention:** no FCA regulation or association policy setting retention periods for CRC files, appraisal-exemption documentation or underwriting files.
- **DLA tables:** no published association DLA table.
- **2027 escrow threshold:** the 2027 HPML escrow small-creditor threshold was not yet published as of 2026-12-04.
- **2026 conforming limit:** I did not fetch FHFA's 2026 release. The $832,750 figure is derived.
- **Not fetched this session, verify before use:**
  - 12 CFR 614.4352 (the 15% one-borrower lending limit);
  - the 12 U.S.C. 2202 CRC "majority not involved" text;
  - a current 614.4955(c) page. Its text is only quoted inside the 2022 Q&A.
