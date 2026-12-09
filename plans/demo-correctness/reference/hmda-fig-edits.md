# HMDA Filing Instructions Guide: editions, file format and edits

This note is for agents that build and test the HMDA loan/application register (LAR) file and the transmittal sheet. It adds to the field list in [hmda-lar-fields.md](../../archive/role-pilot/reference/hmda-lar-fields.md). It does not repeat that list. It gives the published guide editions, the file format rules, all syntactical and validity edits, the conditional rules between fields, and test cases. Nothing in this note is legal advice.

Date read: 2026-12-09

## Sources

| Document | Version | URL |
| --- | --- | --- |
| 2027 FIG (Filing Instructions Guide), data collected in 2027, filed in 2028 | Version 1.0, November 2026 | https://ffiec.cfpb.gov/documentation/fig/2027/overview |
| 2026 FIG, data collected in 2026, filed in 2027 | Version 1.0, October 2025 | https://ffiec.cfpb.gov/documentation/fig/2026/overview |
| 2025 FIG, data collected in 2025, filed in 2026 | Version 1.1, December 2024 (Version 1.0 was July 2024) | https://ffiec.cfpb.gov/documentation/fig/2025/overview |
| Frequently Asked Questions: HMDA Filing | page as served on the date read | https://ffiec.cfpb.gov/documentation/faq/filing-faq |
| Check Digit API page | page as served on the date read | https://ffiec.cfpb.gov/documentation/api/check-digit/ |
| Online LAR Formatting Tool page | page as served on the date read | https://ffiec.cfpb.gov/documentation/tools/online-lar-formatting/ |
| File Format Verification Tool page | page as served on the date read | https://ffiec.cfpb.gov/documentation/tools/file-format-verification/ |
| Regulation C, Appendix C to Part 1003 (check digit procedure) | "current regulation" on the date read | https://www.consumerfinance.gov/rules-policy/regulations/1003/c/ |
| Regulation C, section 1003.2 (definitions) | "current regulation" on the date read | https://www.consumerfinance.gov/rules-policy/regulations/1003/2/ |
| cfpb/hmda-platform source code | commit `66c9bb42533f9e21b9e294185ad705bfc16f5091`, 2026-12-07, branch `master` | https://github.com/cfpb/hmda-platform |

Files read in `cfpb/hmda-platform`:

- `common/src/main/resources/2026EditsDescriptions.txt` and `2027EditsDescriptions.txt` (the edits as a file).
- `hmda/src/main/scala/hmda/validation/engine/2026/` and `2027/` (the list of edits that the platform runs for each year).
- `common/src/main/scala/hmda/parser/filing/` (the file parser), `common/src/main/scala/hmda/util/conversion/ColumnDataFormatter.scala`, `common/src/main/scala/hmda/uli/ULI.scala`, `common/src/main/scala/hmda/model/institution/Agency.scala`, and some edit rule files.

How to read this note:

- "FIG" means the text of the guide. Section 5.3 of each FIG holds the edit tables.
- "Platform source" means behavior that the source code shows at the commit above. It is not a published rule. It can change.
- "NOT VERIFIED" means that no document that was read gives the answer.
- LAR field numbers (for example "field 59") are the numbers in the field list.

## 1. FIG editions

| Data collected in | Filed in | Edition | Version and date | Web page | PDF file |
| --- | --- | --- | --- | --- | --- |
| 2025 | 2026 | 2025 FIG | 1.1, December 2024 | `fig/2025/overview` | NOT VERIFIED |
| 2026 | 2027 | 2026 FIG | 1.0, October 2025 | `fig/2026/overview` | NOT VERIFIED |
| 2027 | 2028 | 2027 FIG | 1.0, November 2026 | `fig/2027/overview` | NOT VERIFIED |

- The web pages are the editions that were read. The site shows no PDF link for these three years. The old address pattern `https://s3.amazonaws.com/cfpb-hmda-public/prod/help/<year>-hmda-fig.pdf` returned HTTP 403 for 2025, 2026 and 2027.
- The 2027 FIG is the latest edition on the site.
- Each year has a separate "Supplemental Guide for Quarterly Filers". It was not read in full. A lender that files only one time each year does not use it.

### Difference between the 2026 FIG and the 2027 FIG

**Layout: there is no difference.** Table 1 (transmittal sheet) has 15 fields in the two editions. Table 2 (LAR) has 110 fields in the two editions. The field order, the field names, the field types and the valid codes are the same. A cell-by-cell comparison found only these changes in Tables 1 and 2: the year in the examples of Calendar Year, Application Date and Action Taken Date, and one typo fix in the description of field 25. The 2027 FIG says: "The required data fields for the 2027 data have not changed from the 2026 data collection and reporting requirements."

The 2027 FIG also changed the Income description in section 4.2.2. The text now says that the amount is in thousands of dollars.

**Edits: there are differences.** The 2027 version log gives them:

| Table | Change in the 2027 FIG |
| --- | --- |
| Table 5 (transmittal sheet) | S303 is back ("Reinstated S303 for LEI cases"). |
| Table 6 (LAR validity) | V609, V625, V626, V627 and V716 have new help text only. V671 lost its second numbered condition (same logic). V695 has new conditions. V710, V711 and V713 have new wording only. |
| Table 7 (LAR quality) | Q607 removed. Q661 added. Q645-2 and Q650-2 removed. Q603, Q614, Q615, Q616, Q617, Q624 to Q629, Q646, Q650 and Q660 changed. |
| Table 8 (macro quality) | Q634 wording changed. |
| Table 10 (transmittal sheet quality) | Q303 now reads only Federal Agency and Federal Taxpayer Identification Number. |

Section 3 gives the detail for the syntactical and validity edits.

### Difference between the 2025 FIG and the 2026 FIG

- Layout: no difference in field count, order or codes. The Property Value example in the 2026 FIG shows that a decimal value is permitted.
- The 2026 FIG added the rule "Do not use scientific notation".
- Edits: V695 condition 3 changed from "four to twelve digits" to "four to seven digits and must not exceed 3000000". Q621 was removed.

## 2. File format

### 2.1 File and rows (FIG sections 2.2 and 3.3)

- The file is a text file. The extension is `.txt`.
- The pipe character `|` separates the fields. Rows are not fixed length.
- Row 1 is the transmittal sheet. It begins with `1`. It has 15 fields.
- Each later row is one LAR row. It begins with `2`. It has 110 fields. Each covered loan or application is on its own line.
- The first field of each row is the record identifier. It counts as field 1.
- Do not add leading zeros to make a field a given length.
- Do not put text in single quotes or double quotes.
- Do not use scientific notation (for example `102.03E4`).
- File name: the FIG, the FAQ and the tools pages give no file name rule. Only the `.txt` extension is required.
- Character set: the FIG does not name one. The Online LAR Formatting Tool page says that the tool makes "pipe-delimited, UTF-8 encoded" files. Platform source: the platform decodes the upload as UTF-8. Use UTF-8 with no byte order mark.
- Header row: there is none. The FAQ points to an example file with the transmittal sheet on line 1 and LAR rows after it.

### 2.2 Field values

- `NA` is in capital letters. It means "not applicable".
- `Exempt` has a capital `E` and lower-case `xempt`. It is the partial exemption value for alphanumeric fields.
- `1111` is the partial exemption code for numeric code fields.
- Two-letter state codes are in capital letters.
- Other text in alphanumeric fields does not need capital letters.
- A field with no value is empty: two pipe characters with nothing between them. The FIG says "leave this data field blank" for the optional fields (for example the second to fifth ethnicity, race, denial reason and AUS fields, the free form text fields, Discount Points and Lender Credits).
- Dates use the format `YYYYMMDD` with no separators. Example from the FIG: July 21, 2027 is `20270721`.
- Loan Amount: dollars. `110500` and `110500.00` are both correct.
- Income: thousands of dollars, rounded to the nearest thousand. $35,500 is `36`. Negative numbers are permitted.
- Rate Spread and Interest Rate: a percentage with at least three decimal places when the number has them. Trailing zeros are optional. Up to 15 decimal places. Rate Spread can be negative.
- Debt-to-Income Ratio and Combined Loan-to-Value Ratio: a percentage. Use decimal places only if the ratio that the lender relied on has them. Up to 15 decimal places.
- NMLSR ID: no leading zeros.
- Trailing delimiter: the FIG gives no rule. Do not write a pipe character after the last field. See 2.3.

### 2.3 What the platform parser does (platform source, not a published rule)

The platform parses the file before it runs the edits. A row that fails the parser gives a formatting error, not an edit. The FAQ says that the File Format Verification Tool tests three things: the file is pipe-delimited, each row has the proper number of fields, and fields that must be integers are integers.

- Lines are split at the line feed character. The first line is the transmittal sheet. All other lines are LAR rows.
- Before the split into fields, the parser removes each double quote character and each control character (code below the space character). A carriage return is a control character, so CRLF line ends are tolerated.
- The parser removes a byte order mark.
- The number of fields must be exactly 15 for the transmittal sheet and exactly 110 for a LAR row. If not, the row has the error "incorrect number of fields".
- The parser removes one trailing pipe character only if the row then has the correct number of pipe characters (15 for the transmittal sheet, 110 for a LAR row). A row that still ends with a pipe character is an error.
- The parser removes spaces at the start and the end of each field.
- The LEI and the ULI must not contain a space or a comma.
- Code fields must be integers. Dates must be real calendar dates in `YYYYMMDD` (the parser is strict: `20270231` is an error).
- `NA` and `Exempt` are compared exactly in numeric fields. `na` or `EXEMPT` is an error there.

### 2.4 Universal Loan Identifier (ULI)

Structure (FIG section 4.2.2 and Regulation C section 1003.4(a)(1)(i)):

1. The first 20 characters are the LEI of the financial institution.
2. Then up to 23 characters identify the loan or application. They are letters, numerals or both. They are unique in the institution. They must not contain information that could directly identify the applicant or borrower.
3. The last two characters are the check digit.

The ULI is 23 to 45 characters (V608). The FIG example is `10BX939C5543TQA1144M999143X38`.

Check digit algorithm (Regulation C, Appendix C; ISO/IEC 7064, MOD 97-10):

1. Take the LEI and the loan characters as one string. Replace each letter with a number: A = 10, B = 11, C = 12, D = 13, E = 14, F = 15, G = 16, H = 17, I = 18, J = 19, K = 20, L = 21, M = 22, N = 23, O = 24, P = 25, Q = 26, R = 27, S = 28, T = 29, U = 30, V = 31, W = 32, X = 33, Y = 34, Z = 35. Letters are not case-sensitive. Numerals stay as they are.
2. Append two zeros to the right.
3. Divide the number by 97 and take the remainder.
4. Subtract the remainder from 98. If the result has one digit, add a leading 0.
5. The two digits are the check digit. Append them to the string from step 1.

Official worked example (Appendix C):

- LEI `10Bx939c5543TqA1144M`, loan characters `999143X`. Combined string: `10Bx939c5543TqA1144M999143X`.
- Step 1 result: `10113393912554329261011442299914333`.
- Step 2 result: `1011339391255432926101144229991433300`.
- Step 3 result: 60.
- Step 4 result: 38.
- ULI: `10Bx939c5543TqA1144M999143X38`.

Validation (Appendix C): replace the letters of the full ULI with numbers, then divide by 97. If the remainder is 1, the ULI has no transcription error. For the example, the number is `1011339391255432926101144229991433338` and the remainder is 1.

The numbers have up to about 90 digits. Use integer arithmetic of unlimited size (Python `int`). Do not use floating point.

Platform source: the check digit tool accepts a loan string of 21 to 43 characters and a ULI of 23 to 45 characters. The characters must be letters or numerals.

### 2.5 Non-Universal Loan Identifier (NULI)

A NULI is only for an institution that does not report the ULI under the 2018 HMDA Rule (partial exemption). It has up to 22 characters, letters or numerals. It is unique in the institution. It has no check digit. Platform source: V609 does not run when field 3 has 22 characters or fewer, because the platform then reads the value as a NULI. Whether a Farm Credit System lender can use a NULI is NOT VERIFIED. Use a ULI.

## 3. Edits

### 3.1 The four kinds (FIG section 5.1)

| Kind | What it checks | Effect |
| --- | --- | --- |
| Syntactical (S) | The file format and the filing year. | The filer must correct the file and upload it again. |
| Validity (V) | Valid values in each field, and required links between fields. | The filer must correct the file and upload it again. |
| Quality (Q) | Values that are not expected. | The filer must confirm that the values are correct, or correct the file. |
| Macro quality (Q) | The file as a whole. | The filer must confirm, or correct the file. |

- An edit can have numbered conditions. The platform reports a condition as the edit ID, a hyphen and the number (for example `V613-2`). The edits file uses the same form.
- All conditions of an edit must be true for the edit to pass.
- The edits as a file: `common/src/main/resources/<year>EditsDescriptions.txt` in `cfpb/hmda-platform`. The format is `Edit #|Edit Details|Affected Data Fields`. Each FIG edit table also has an "Export CSV" button.

Counts in the FIG tables:

| Year | Syntactical | Validity | Quality | Macro quality |
| --- | --- | --- | --- | --- |
| 2026 FIG | 6 | 118 | 52 | 7 |
| 2027 FIG | 7 | 118 | 52 | 7 |

### 3.2 Syntactical edits (2027 FIG, Tables 4, 5 and 6): all 7

| ID | Row | Fields | Condition to pass |
| --- | --- | --- | --- |
| S300 | Transmittal sheet and LAR | Record Identifier | The first row begins with 1. Each later row begins with 2. |
| S301 | LAR | Legal Entity Identifier (LEI), field 2 | The LEI in each LAR row is the same as the LEI in the transmittal sheet. Platform source: the comparison ignores case. |
| S302 | Transmittal sheet | Calendar Year | Calendar Year is the filing year that the filer selected at the start of the filing. |
| S303 | Transmittal sheet | Legal Entity Identifier (LEI) | The LEI is the LEI of the institution for which the filer files. |
| S304 | Transmittal sheet and LAR | Total Number of Entries Contained in Submission | The value is the same as the number of LAR rows in the file. |
| S305 | LAR | All data fields in the LAR | No LAR row is a duplicate of a different LAR row ("a duplicate transaction"). |
| S306 | LAR | Universal Loan Identifier (ULI); Action Taken | If Action Taken equals 1, the ULI is not in a different row with Action Taken 1. |

2026 FIG: the same list without S303 (6 edits). The texts of the other six are the same.

Difference between the FIG and the platform for 2026: the platform source runs S303 for 2026 files also (`TsEngine2026` and `2026EditsDescriptions.txt` contain S303, LEI only). The 2026 FIG Version 1.0 does not list S303. A file that passes S303 is correct for the two years.

### 3.3 Validity edits for the transmittal sheet (2027 FIG, Tables 4 and 5): 10

These are the same in the 2026 FIG.

| ID | Fields (transmittal sheet field number) | Condition to pass |
| --- | --- | --- |
| V600 | Legal Entity Identifier (LEI): transmittal sheet 15 and LAR 2 | The LEI is alphanumeric, has 20 characters and is not blank. |
| V601 | Financial Institution Name (2); Contact Person's Name (5); Contact Person's E-mail Address (7); Contact Person's Office Street Address (8); Contact Person's Office City (9) | None of the five fields is blank. |
| V602 | Calendar Quarter (4) | Calendar Quarter equals 4. Not blank. |
| V603 | Contact Person's Telephone Number (6) | The format is `999-999-9999`. Not blank. |
| V604 | Contact Person's Office State (10) | A two-letter state code. Not blank. |
| V605 | Contact Person's Office ZIP Code (11) | The format is `12345-1010` or `12345`. Not blank. |
| V606 | Total Number of Entries Contained in Submission (13) | A whole number greater than zero. Not blank. |
| V607 | Federal Taxpayer Identification Number (14) | The format is `99-9999999`. Not blank. |
| V717 | Contact Person's E-mail Address (7) | The format is `name@example.com` (an e-mail address format). Not blank. |
| V719 | Financial Institution Name (2); LEI (15) | 1) The name does not contain only numbers. 2) The name is not the same text as the LEI. |

### 3.4 Validity edits for the LAR (2027 FIG, Table 6): 108

Short names in this table. Each one is an exact field or set of fields in the field list.

| Short name | Exact field name | Field number |
| --- | --- | --- |
| Eth-A n | Ethnicity of Applicant or Borrower: n | 19 to 23 |
| Eth-A text | Ethnicity of Applicant or Borrower: Free Form Text Field for Other Hispanic or Latino | 24 |
| Eth-C n | Ethnicity of Co-Applicant or Co-Borrower: n | 25 to 29 |
| Eth-C text | Ethnicity of Co-Applicant or Co-Borrower: Free Form Text Field for Other Hispanic or Latino | 30 |
| Eth-A observed | Ethnicity of Applicant or Borrower Collected on the Basis of Visual Observation or Surname | 31 |
| Eth-C observed | Ethnicity of Co-Applicant or Co-Borrower Collected on the Basis of Visual Observation or Surname | 32 |
| Race-A n | Race of Applicant or Borrower: n | 33 to 37 |
| Race-A text | The three Race of Applicant or Borrower free form text fields | 38, 39, 40 |
| Race-C n | Race of Co-Applicant or Co-Borrower: n | 41 to 45 |
| Race-C text | The three Race of Co-Applicant or Co-Borrower free form text fields | 46, 47, 48 |
| Race-A observed | Race of Applicant or Borrower Collected on the Basis of Visual Observation or Surname | 49 |
| Race-C observed | Race of Co-Applicant or Co-Borrower Collected on the Basis of Visual Observation or Surname | 50 |
| Sex-A, Sex-C | Sex of Applicant or Borrower; Sex of Co-Applicant or Co-Borrower | 51, 52 |
| Sex-A observed, Sex-C observed | Sex of (Co-)Applicant or (Co-)Borrower Collected on the Basis of Visual Observation or Surname | 53, 54 |
| Age-A, Age-C | Age of Applicant or Borrower; Age of Co-Applicant or Co-Borrower | 55, 56 |
| Score-A, Score-C | Credit Score of Applicant or Borrower; Credit Score of Co-Applicant or Co-Borrower | 62, 63 |
| Model-A, Model-A text | Applicant or Borrower, Name and Version of Credit Scoring Model; its Conditional Free Form Text Field for Code 8 | 64, 65 |
| Model-C, Model-C text | Co-Applicant or Co-Borrower, Name and Version of Credit Scoring Model; its Conditional Free Form Text Field for Code 8 | 66, 67 |
| Denial n, Denial text | Reason for Denial: n; Reason for Denial: Conditional Free Form Text Field for Code 9 | 68 to 71, 72 |
| MAU | Multifamily Affordable Units | 92 |
| AUS n, AUS text | Automated Underwriting System: n; its Conditional Free Form Text Field for Code 5 | 96 to 100, 101 |
| Result n, Result text | Automated Underwriting System Result: n; its Conditional Free Form Text Field for Code 16 | 102 to 106, 107 |

Terms in this table:

- ETH-LIST = 1, 11, 12, 13, 14, 2.
- RACE-LIST = 1, 2, 21, 22, 23, 24, 25, 26, 27, 3, 4, 41, 42, 43, 44, 5.
- "Non-natural applicant" = Eth-A 1 equals 4, and Race-A 1 equals 7, and Sex-A equals 4. This is the definition in the edit texts.
- "Non-natural co-applicant" = Eth-C 1 equals 4, and Race-C 1 equals 7, and Sex-C equals 4.
- "No co-applicant" = Eth-C 1 equals 5, and Race-C 1 equals 8, and Sex-C equals 5.
- "NA/Exempt" = the value `NA` or the value `Exempt`.
- "and the reverse" = the FIG says "and the reverse must be true".
- "Not blank" = the field cannot be left blank.

| ID | Fields | Condition to pass |
| --- | --- | --- |
| V608 | ULI or NULI (3) | 1) A ULI is alphanumeric, 23 to 45 characters, not blank. 2) A NULI is alphanumeric, 1 to 22 characters, and is not `NA`, `Exempt`, `1111` or blank. |
| V609 | ULI (3) | The check digit calculation on the ULI shows no transcription error (see 2.4). |
| V610 | Application Date (4); Action Taken (11) | 1) Application Date is a valid `YYYYMMDD` date or `NA`. Not blank. 2) If Action Taken equals 6, Application Date is `NA`, and the reverse. |
| V611 | Loan Type (5) | Equals 1, 2, 3 or 4. Not blank. |
| V612 | Loan Purpose (6); Preapproval (7) | 1) Loan Purpose equals 1, 2, 31, 32, 4 or 5. Not blank. 2) If Preapproval equals 1, Loan Purpose equals 1. |
| V613 | Preapproval (7); Action Taken (11) | 1) Preapproval equals 1 or 2. Not blank. 2) If Action Taken equals 7 or 8, Preapproval equals 1. 3) If Action Taken equals 3, 4, 5 or 6, Preapproval equals 2. 4) If Preapproval equals 1, Action Taken equals 1, 2, 7 or 8. |
| V614 | Preapproval (7); Loan Purpose (6); MAU (92); Reverse Mortgage (108); Open-End Line of Credit (109) | 1) If Loan Purpose equals 2, 4, 31, 32 or 5, Preapproval equals 2. 2) If MAU is a number, Preapproval equals 2. 3) If Reverse Mortgage equals 1, Preapproval equals 2. 4) If Open-End Line of Credit equals 1, Preapproval equals 2. |
| V615 | Construction Method (8); Manufactured Home Land Property Interest (90); Manufactured Home Secured Property Type (89) | 1) Construction Method equals 1 or 2. Not blank. 2) If Manufactured Home Land Property Interest equals 1, 2, 3 or 4, Construction Method equals 2. 3) If Manufactured Home Secured Property Type equals 1 or 2, Construction Method equals 2. |
| V616 | Occupancy Type (9) | Equals 1, 2 or 3. Not blank. |
| V617 | Loan Amount (10) | A number greater than or equal to 0. Not blank. |
| V618 | Action Taken (11) | Equals 1, 2, 3, 4, 5, 6, 7 or 8. Not blank. |
| V619 | Action Taken Date (12); Application Date (4); Action Taken (11) | 1) Action Taken Date is a valid `YYYYMMDD` date. Not blank. 2) Action Taken Date is in the reporting year. 3) If Action Taken equals 1, 2, 3, 4, 5, 7 or 8, Action Taken Date is on or after Application Date. |
| V620 | Street Address (13) | Not blank. |
| V621 | City (14) | Not blank. |
| V622 | Street Address (13); City (14); State (15); ZIP Code (16) | If Street Address is not `NA` or `Exempt`, then City, State and ZIP Code are given and are not `NA`. |
| V623 | State (15) | A two-letter state code or `NA`. Not blank. |
| V624 | ZIP Code (16) | The format is `12345-1010`, `12345`, `NA` or `Exempt`. Not blank. |
| V625 | Census Tract (18) | 1) An eleven-digit number or `NA`. Not blank. 2) If not `NA`, the number is a valid census tract number of the U.S. Census Bureau. |
| V626 | County (17) | A five-digit FIPS code or `NA`. Not blank. |
| V627 | Census Tract (18); County (17) | If County and Census Tract are not `NA`, the first five digits of Census Tract are the same as County. |
| V628 | Eth-A 1 to 5; Eth-A text | 1) Eth-A 1 equals a code in ETH-LIST, or 3, or 4. It is not blank, unless Eth-A text has an ethnicity. 2) Eth-A 2 to 5 each equal a code in ETH-LIST or are blank. 3) Each code is reported only one time. 4) If Eth-A 1 equals 3 or 4, Eth-A 2 to 5 are blank. |
| V629 | Eth-A observed; Eth-A 1 to 5; Eth-A text | 1) Eth-A observed equals 1, 2 or 3. Not blank. 2) If Eth-A observed equals 1, then Eth-A 1 equals 1 or 2, Eth-A 2 equals 1, 2 or blank, and Eth-A 3 to 5 are blank. 3) If Eth-A observed equals 2, then Eth-A 1 equals a code in ETH-LIST or 3. It is not blank, unless Eth-A text has an ethnicity. |
| V630 | Eth-A 1; Eth-A observed | If Eth-A 1 equals 4, Eth-A observed equals 3. |
| V631 | Eth-C 1 to 5; Eth-C text | 1) Eth-C 1 equals a code in ETH-LIST, or 3, 4 or 5. It is not blank, unless Eth-C text has an ethnicity. 2) Eth-C 2 to 5 each equal a code in ETH-LIST or are blank. 3) Each code is reported only one time. 4) If Eth-C 1 equals 3, 4 or 5, Eth-C 2 to 5 are blank. |
| V632 | Eth-C observed; Eth-C 1 to 5; Eth-C text | 1) Eth-C observed equals 1, 2, 3 or 4. Not blank. 2) If Eth-C observed equals 1, then Eth-C 1 equals 1 or 2, Eth-C 2 equals 1, 2 or blank, and Eth-C 3 to 5 are blank. 3) If Eth-C observed equals 2, then Eth-C 1 equals a code in ETH-LIST or 3. It is not blank, unless Eth-C text has an ethnicity. |
| V633 | Eth-C 1; Eth-C observed | If Eth-C 1 equals 4, Eth-C observed equals 3. |
| V634 | Eth-C 1; Eth-C observed | If Eth-C 1 equals 5, Eth-C observed equals 4, and the reverse. |
| V635 | Race-A 1 to 5; Race-A text | 1) Race-A 1 equals a code in RACE-LIST, or 6, or 7. It is not blank, unless a Race-A text field has a race. 2) Race-A 2 to 5 each equal a code in RACE-LIST or are blank. 3) Each code is reported only one time. 4) If Race-A 1 equals 6 or 7, Race-A 2 to 5 are blank. |
| V636 | Race-A observed; Race-A 1 to 5; Race-A text | 1) Race-A observed equals 1, 2 or 3. Not blank. 2) If Race-A observed equals 1, then Race-A 1 equals 1, 2, 3, 4 or 5, and Race-A 2 to 5 each equal 1, 2, 3, 4, 5 or blank. 3) If Race-A observed equals 2, then Race-A 1 equals a code in RACE-LIST or 6 (not blank, unless a Race-A text field has a race), and Race-A 2 to 5 each equal a code in RACE-LIST or are blank. |
| V637 | Race-A 1; Race-A observed | If Race-A 1 equals 7, Race-A observed equals 3. |
| V638 | Race-C 1 to 5; Race-C text | 1) Race-C 1 equals a code in RACE-LIST, or 6, 7 or 8. It is not blank, unless a Race-C text field has a race. 2) Race-C 2 to 5 each equal a code in RACE-LIST or are blank. 3) Each code is reported only one time. 4) If Race-C 1 equals 6, 7 or 8, Race-C 2 to 5 are blank. |
| V639 | Race-C observed; Race-C 1 to 5; Race-C text | 1) Race-C observed equals 1, 2, 3 or 4. Not blank. 2) If Race-C observed equals 1, then Race-C 1 equals 1, 2, 3, 4 or 5, and Race-C 2 to 5 each equal 1, 2, 3, 4, 5 or blank. 3) If Race-C observed equals 2, then Race-C 1 equals a code in RACE-LIST or 6 (not blank, unless a Race-C text field has a race), and Race-C 2 to 5 each equal a code in RACE-LIST or are blank. |
| V640 | Race-C 1; Race-C observed | If Race-C 1 equals 7, Race-C observed equals 3. |
| V641 | Race-C 1; Race-C observed | If Race-C 1 equals 8, Race-C observed equals 4, and the reverse. |
| V642 | Sex-A; Sex-A observed | 1) Sex-A equals 1, 2, 3, 4 or 6. Not blank. 2) Sex-A observed equals 1, 2 or 3. Not blank. |
| V643 | Sex-A; Sex-A observed | If Sex-A observed equals 1, Sex-A equals 1 or 2. |
| V644 | Sex-A; Sex-A observed | 1) If Sex-A observed equals 2, Sex-A equals 1, 2, 3 or 6. 2) If Sex-A equals 6, Sex-A observed equals 2 or 3. |
| V645 | Sex-A; Sex-A observed | If Sex-A equals 4, Sex-A observed equals 3. |
| V646 | Sex-C; Sex-C observed | 1) Sex-C equals 1, 2, 3, 4, 5 or 6. Not blank. 2) Sex-C observed equals 1, 2, 3 or 4. Not blank. |
| V647 | Sex-C; Sex-C observed | If Sex-C observed equals 1, Sex-C equals 1 or 2. |
| V648 | Sex-C; Sex-C observed | 1) If Sex-C observed equals 2, Sex-C equals 1, 2, 3 or 6. 2) If Sex-C equals 6, Sex-C observed equals 2 or 3. |
| V649 | Sex-C; Sex-C observed | If Sex-C equals 4, Sex-C observed equals 3. |
| V650 | Sex-C; Sex-C observed | If Sex-C observed equals 4, Sex-C equals 5, and the reverse. |
| V651 | Age-A; Eth-A 1; Race-A 1; Sex-A; Action Taken (11) | 1) Age-A is a whole number greater than zero. Not blank. 2) If the applicant is a non-natural applicant and Action Taken does not equal 6, Age-A equals 8888. |
| V652 | Age-C; Eth-C 1; Race-C 1; Sex-C; Action Taken (11) | 1) Age-C is a whole number greater than zero. Not blank. 2) If the co-applicant is a non-natural co-applicant and Action Taken does not equal 6, Age-C equals 8888. |
| V654 | Income (57); MAU (92) | 1) Income is a positive or negative integer (rounded to the nearest thousand) or `NA`. Not blank. 2) If MAU is a number, Income is `NA`. |
| V655 | Income (57); Eth-A 1; Race-A 1; Sex-A; Eth-C 1; Race-C 1; Sex-C; Action Taken (11) | 1) If the applicant is a non-natural applicant and Action Taken does not equal 6, Income is `NA`. 2) If the co-applicant is a non-natural co-applicant and Action Taken does not equal 6, Income is `NA`. |
| V656 | Type of Purchaser (58); Action Taken (11) | 1) Type of Purchaser equals 0, 1, 2, 3, 4, 5, 6, 71, 72, 8 or 9. Not blank. 2) If Action Taken equals 2, 3, 4, 5, 7 or 8, Type of Purchaser equals 0. |
| V657 | Rate Spread (59); Action Taken (11); Reverse Mortgage (108) | 1) Rate Spread is a number, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 3, 4, 5, 6 or 7, Rate Spread is NA/Exempt. 3) If Reverse Mortgage equals 1, Rate Spread is NA/Exempt. |
| V658 | HOEPA Status (60); Action Taken (11) | 1) HOEPA Status equals 1, 2 or 3. Not blank. 2) If Action Taken equals 2, 3, 4, 5, 7 or 8, HOEPA Status equals 3. |
| V659 | Lien Status (61) | Equals 1 or 2. Not blank. |
| V660 | Score-A; Model-A | 1) Score-A is a number. Not blank. 2) Model-A equals 1111, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14 or 15. |
| V661 | Score-A; Model-A | If Score-A equals 8888, Model-A equals 9, and the reverse. |
| V662 | Model-A; Model-A text | 1) If Model-A equals 1111, 1, 2, 3, 4, 5, 6, 7, 9, 11, 12, 13, 14 or 15, Model-A text is blank, and the reverse. 2) If Model-A equals 8, Model-A text is not blank, and the reverse. |
| V663 | Action Taken (11); Score-A; Model-A; Model-A text | If Action Taken equals 4, 5 or 6, then Score-A equals 8888 or 1111, Model-A equals 9 or 1111, and Model-A text is blank. |
| V664 | Action Taken (11); Score-C; Model-C; Model-C text | If Action Taken equals 4, 5 or 6, then Score-C equals 8888 or 1111, Model-C equals 9 or 1111, and Model-C text is blank. |
| V665 | Score-C; Model-C | 1) Score-C is a number. Not blank. 2) Model-C equals 1111, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 or 15. Not blank. |
| V666 | Score-C; Model-C | 1) If Score-C equals 8888, Model-C equals 9, and the reverse. 2) If Score-C equals 9999, Model-C equals 10, and the reverse. |
| V667 | Model-C; Model-C text | 1) If Model-C equals 1111, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14 or 15, Model-C text is blank, and the reverse. 2) If Model-C equals 8, Model-C text is not blank, and the reverse. |
| V668 | Score-A; Score-C; Eth-A 1; Race-A 1; Sex-A; Eth-C 1; Race-C 1; Sex-C | 1) If the applicant is a non-natural applicant, Score-A equals 8888 or 1111. 2) If the co-applicant is a non-natural co-applicant, Score-C equals 8888 or 1111. |
| V669 | Denial 1 to 4 | 1) Denial 1 equals 1111, 1, 2, 3, 4, 5, 6, 7, 8, 9 or 10. Not blank. 2) Denial 2 to 4 each equal 1, 2, 3, 4, 5, 6, 7, 8, 9 or are blank. 3) Each code is reported only one time. 4) If Denial 1 equals 1111 or 10, Denial 2 to 4 are blank. |
| V670 | Action Taken (11); Denial 1 | 1) If Action Taken equals 3 or 7, Denial 1 equals 1111, 1, 2, 3, 4, 5, 6, 7, 8 or 9. 2) If Denial 1 equals 1 to 9, Action Taken equals 3 or 7. 3) If Action Taken equals 1, 2, 4, 5, 6 or 8, Denial 1 equals 1111 or 10. 4) If Denial 1 equals 10, Action Taken equals 1, 2, 4, 5, 6 or 8. |
| V671 | Denial 1 to 4; Denial text | If one of Denial 1 to 4 equals 9, Denial text is not blank, and the reverse. |
| V672 | Total Loan Costs (73); Total Points and Fees (74); Action Taken (11); Reverse Mortgage (108); Open-End Line of Credit (109); Business or Commercial Purpose (110) | 1) Total Loan Costs is a number greater than or equal to 0, `NA` or `Exempt`. Not blank. 2) If Total Points and Fees is a number greater than or equal to 0, Total Loan Costs is `NA`. 3) If Reverse Mortgage equals 1, Total Loan Costs is NA/Exempt. 4) If Open-End Line of Credit equals 1, Total Loan Costs is NA/Exempt. 5) If Business or Commercial Purpose equals 1, Total Loan Costs is NA/Exempt. 6) If Action Taken equals 2, 3, 4, 5, 7 or 8, Total Loan Costs is NA/Exempt. |
| V673 | Total Points and Fees (74); Total Loan Costs (73); Action Taken (11); Reverse Mortgage (108); Business or Commercial Purpose (110) | 1) Total Points and Fees is a number greater than or equal to 0, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 2, 3, 4, 5, 6, 7 or 8, Total Points and Fees is NA/Exempt. 3) If Reverse Mortgage equals 1, it is NA/Exempt. 4) If Business or Commercial Purpose equals 1, it is NA/Exempt. 5) If Total Loan Costs is a number greater than or equal to 0, Total Points and Fees is `NA`. |
| V674 | Origination Charges (75); Reverse Mortgage (108); Open-End Line of Credit (109); Business or Commercial Purpose (110); Action Taken (11) | 1) Origination Charges is a number greater than or equal to 0, `Exempt` or `NA`. Not blank. 2) If Reverse Mortgage equals 1, it is NA/Exempt. 3) If Open-End Line of Credit equals 1, it is NA/Exempt. 4) If Business or Commercial Purpose equals 1, it is NA/Exempt. 5) If Action Taken equals 2, 3, 4, 5, 7 or 8, it is NA/Exempt. |
| V675 | Discount Points (76); Reverse Mortgage (108); Open-End Line of Credit (109); Business or Commercial Purpose (110); Action Taken (11) | 1) Discount Points is a number greater than 0, blank, `Exempt` or `NA`. 2) If Reverse Mortgage equals 1, it is NA/Exempt. 3) If Open-End Line of Credit equals 1, it is NA/Exempt. 4) If Business or Commercial Purpose equals 1, it is NA/Exempt. 5) If Action Taken equals 2, 3, 4, 5, 7 or 8, it is NA/Exempt. |
| V676 | Lender Credits (77); Reverse Mortgage (108); Open-End Line of Credit (109); Business or Commercial Purpose (110); Action Taken (11) | 1) Lender Credits is a number greater than 0, blank, `Exempt` or `NA`. 2) If Reverse Mortgage equals 1, it is NA/Exempt. 3) If Open-End Line of Credit equals 1, it is NA/Exempt. 4) If Business or Commercial Purpose equals 1, it is NA/Exempt. 5) If Action Taken equals 2, 3, 4, 5, 7 or 8, it is NA/Exempt. |
| V677 | Interest Rate (78); Action Taken (11) | 1) Interest Rate is a number greater than or equal to 0, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 3, 4, 5 or 7, Interest Rate is NA/Exempt. |
| V678 | Prepayment Penalty Term (79); Action Taken (11); Reverse Mortgage (108); Business or Commercial Purpose (110); Loan Term (82) | 1) Prepayment Penalty Term is a whole number greater than 0, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 6, it is NA/Exempt. 3) If Reverse Mortgage equals 1, it is NA/Exempt. 4) If Business or Commercial Purpose equals 1, it is NA/Exempt. 5) If Prepayment Penalty Term and Loan Term are both numbers, Prepayment Penalty Term is less than or equal to Loan Term. |
| V679 | Debt-to-Income Ratio (80); MAU (92); Action Taken (11) | 1) Debt-to-Income Ratio is a number, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 4, 5 or 6, it is NA/Exempt. 3) If MAU is a number, it is NA/Exempt. |
| V680 | Debt-to-Income Ratio (80); Eth-A 1; Race-A 1; Sex-A; Eth-C 1; Race-C 1; Sex-C | 1) If the applicant is a non-natural applicant and there is no co-applicant, Debt-to-Income Ratio is NA/Exempt. 2) If the applicant is a non-natural applicant and the co-applicant is a non-natural co-applicant, Debt-to-Income Ratio is NA/Exempt. |
| V681 | Combined Loan-to-Value Ratio (81); Action Taken (11) | 1) Combined Loan-to-Value Ratio is a number greater than 0, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 4, 5 or 6, it is NA/Exempt. |
| V682 | Loan Term (82); Reverse Mortgage (108) | 1) Loan Term is a whole number greater than zero, `Exempt` or `NA`. Not blank. 2) If Reverse Mortgage equals 1, Loan Term is NA/Exempt. |
| V683 | Introductory Rate Period (83) | A whole number greater than zero, `Exempt` or `NA`. Not blank. |
| V684 | Balloon Payment (84) | Equals 1111, 1 or 2. Not blank. |
| V685 | Interest-Only Payments (85) | Equals 1111, 1 or 2. Not blank. |
| V686 | Negative Amortization (86) | Equals 1111, 1 or 2. Not blank. |
| V687 | Other Non-Amortizing Features (87) | Equals 1111, 1 or 2. Not blank. |
| V688 | Property Value (88); Action Taken (11) | 1) Property Value is a number greater than 0, `Exempt` or `NA`. Not blank. 2) If Action Taken equals 4 or 5, Property Value is NA/Exempt. |
| V689 | Manufactured Home Secured Property Type (89); MAU (92); Construction Method (8) | 1) Equals 1111, 1, 2 or 3. Not blank. 2) If MAU is a number, it equals 1111 or 3. 3) If Construction Method equals 1, it equals 1111 or 3. |
| V690 | Manufactured Home Land Property Interest (90); MAU (92); Construction Method (8) | 1) Equals 1111, 1, 2, 3, 4 or 5. Not blank. 2) If MAU is a number, it equals 1111 or 5. 3) If Construction Method equals 1, it equals 1111 or 5. |
| V691 | Total Units (91) | A whole number greater than 0. Not blank. |
| V692 | MAU (92); Total Units (91) | 1) MAU is a whole number, `Exempt` or `NA`. Not blank. 2) If Total Units is less than 5, MAU is NA/Exempt. 3) If Total Units is greater than or equal to 5, MAU is less than or equal to Total Units, or is NA/Exempt. |
| V693 | Submission of Application (93); Action Taken (11) | 1) Submission of Application equals 1111, 1, 2 or 3. Not blank. 2) If Action Taken equals 6, it equals 1111 or 3. 3) If it equals 3, Action Taken equals 6. |
| V694 | Initially Payable to Your Institution (94); Action Taken (11) | 1) Initially Payable to Your Institution equals 1111, 1, 2 or 3. Not blank. 2) If Action Taken equals 6, it equals 1111 or 3. 3) If Action Taken equals 1, it equals 1111, 1 or 2. |
| V695 | Mortgage Loan Originator NMLSR Identifier (95) | 1) A valid NMLSR ID in integer format, `NA` or `Exempt`. Not blank. 2) Not only the number zero. 3) Four to seven digits or `NA`, and not more than 3000000. 4) Begins with a non-zero numeral. 5) Not the value 1111, 7777, 8888 or 9999. |
| V696 | AUS 1 to 5; Result 1 to 5 | 1) AUS 1 equals 1111, 1, 2, 3, 4, 5, 6 or 7 and is not blank. AUS 2 to 5 each equal 1, 2, 3, 4, 5, 7 or are blank. 2) Result 1 equals 1111 or a code from 1 to 24 and is not blank. Result 2 to 5 each equal a code from 1 to 16 or from 18 to 24, or are blank. 3) The number of reported AUS fields equals the number of reported Result fields. |
| V699 | AUS 1 to 5; Result 1 to 5 | If AUS n equals 5, the Result n with the same n equals a code from 1 to 16 or from 18 to 24. |
| V700 | AUS 1 to 5; Result 1 to 5 | 1) If AUS 1 equals 6, then Result 1 equals 17, and AUS 2 to 5 and Result 2 to 5 are blank. 2) If Result 1 equals 17, then AUS 1 equals 6, and AUS 2 to 5 and Result 2 to 5 are blank. |
| V701 | AUS 2 to 5; Result 2 to 5 | If AUS n is blank, the Result n with the same n is blank. |
| V702 | AUS 1 to 5; AUS text | If one of AUS 1 to 5 equals 5, AUS text is not blank. If AUS text is not blank, one of AUS 1 to 5 equals 5. |
| V703 | Result 1 to 5; Result text | If one of Result 1 to 5 equals 16, Result text is not blank. If Result text is not blank, one of Result 1 to 5 equals 16. |
| V704 | Action Taken (11); AUS 1; Result 1 | 1) If Action Taken equals 6, AUS 1 equals 1111 or 6. 2) If Action Taken equals 6, Result 1 equals 1111 or 17. |
| V705 | AUS 1; Result 1; Eth-A 1; Race-A 1; Sex-A; Eth-C 1; Race-C 1; Sex-C | 1) If the applicant is a non-natural applicant and there is no co-applicant, AUS 1 equals 1111 or 6 and Result 1 equals 1111 or 17. 2) If the applicant is a non-natural applicant and the co-applicant is a non-natural co-applicant, AUS 1 equals 1111 or 6 and Result 1 equals 1111 or 17. |
| V706 | Reverse Mortgage (108) | Equals 1111, 1 or 2. Not blank. |
| V707 | Open-End Line of Credit (109) | Equals 1111, 1 or 2. Not blank. |
| V708 | Business or Commercial Purpose (110) | Equals 1111, 1 or 2. Not blank. |
| V709 | Street Address (13); City (14); ZIP Code (16) | If one of the three is `Exempt`, all three are `Exempt`. |
| V710 | Score-A; Score-C; Model-A; Model-A text; Model-C; Model-C text | If the credit score exemption is taken: 1) Score-A, Score-C, Model-A and Model-C all equal 1111. 2) Model-A text and Model-C text are blank. Platform source: the exemption "is taken" when one of the four fields equals 1111. |
| V711 | Denial 1 to 4; Denial text | If the reason for denial exemption is taken: 1) Denial 1 equals 1111. 2) Denial 2 to 4 and Denial text are blank. |
| V712 | Total Loan Costs (73); Total Points and Fees (74) | If the exemption is taken, both fields are `Exempt`. Platform source: if one is `Exempt`, the other must be `Exempt`. |
| V713 | AUS 1 to 5; AUS text; Result 1 to 5; Result text | If the AUS exemption is taken: 1) AUS 1 and Result 1 equal 1111. 2) AUS 2 to 5, AUS text, Result 2 to 5 and Result text are blank. Platform source: the exemption "is taken" when AUS 1 or Result 1 equals 1111. |
| V714 | Submission of Application (93); Initially Payable to Your Institution (94) | If the application channel exemption is taken, both fields equal 1111. |
| V715 | Balloon Payment (84); Interest-Only Payments (85); Negative Amortization (86); Other Non-Amortizing Features (87) | If the non-amortizing features exemption is taken, all four fields equal 1111. |
| V716 | County (17); State (15) | If State and County are not `NA`, the County is in the State. |
| V720 | Score-A; Score-C; Model-A; Model-C | 1) If Model-A equals 1, 2, 3, 4, 5, 6, 11 or 12, Score-A is 280 or above. 2) If Model-C equals 1, 2, 3, 4, 5, 6, 11 or 12, Score-C is 280 or above. 3) If Model-A equals 13, 14 or 15, Score-A is 300 or above. 4) If Model-C equals 13, 14 or 15, Score-C is 300 or above. |
| V721 | Age-A; Age-C | 1) If Age-A is not 8888, it is the age. It is not 9999 or 1111. 2) If Age-C is not 8888 or 9999, it is the age. It is not 1111. |

Notes on the table:

- The IDs V653, V697, V698 and V718 are not in Table 6 of the 2026 FIG or the 2027 FIG. Do not invent conditions for them.
- V625-2, V626 and V716 need reference data: the census tract list, the county list and the state of each county for the filing year. An offline test can check the format, V627, and a small fixture of known counties and tracts.
- V619-2: "the reporting year" is the Calendar Year of the transmittal sheet.

### 3.5 Syntactical and validity edits: 2026 FIG compared with 2027 FIG

The 2026 FIG has the same 118 validity edit IDs. These are all the differences.

| ID | 2026 FIG | 2027 FIG |
| --- | --- | --- |
| S303 | Not in the FIG. (The platform source runs it for 2026.) | In the FIG. |
| V609 | "Based on the check digit calculation, the ULI contains a transcription error." | Adds "(the last two digits of the ULI)" and a pointer to the check digit tool. Same check. |
| V625, V626, V627, V716 | No help sentence. | Each condition adds a sentence that points to the FFIEC Geocoding System. Same checks. |
| V671 | Two numbered conditions: 1) code 9 is reported but the text field is blank; 2) the text field has text but code 9 is not reported. | One condition with "and the reverse must be true". Same check. |
| V695 | Conditions 1 to 3 only. Condition 3: "four to seven digits and must not exceed 3000000". | Condition 3 adds "or NA". New condition 4 (begins with a non-zero number). New condition 5 (not 1111, 7777, 8888 or 9999). |
| V710, V711, V713 | "If the ... exemption election is taken" is in the first sentence. | The phrase is in each numbered condition. Same checks. |
| V608, V670, V690 | Typing errors in the 2026 table (a field label, a condition number, a missing line break). | Corrected. Same checks. |

### 3.6 Quality and macro quality edits: count and five examples

- 2027 FIG: 52 quality edits (50 in Table 7 for the LAR, Q647 in Table 9, Q303 in Table 10) and 7 macro quality edits (Q634 to Q640 in Table 8).
- 2026 FIG: 52 quality edits and 7 macro quality edits. The 2026 FIG has Q607 and does not have Q661.

Five examples (2027 FIG text):

| ID | Kind | Fields | Condition |
| --- | --- | --- | --- |
| Q629 | Quality | Action Taken; Total Units; Loan Purpose; Income; Business or Commercial Purpose | If Action Taken equals 1, 2, 3, 4, 5, 7 or 8, Total Units is 4 or less, Loan Purpose equals 1, 2 or 4, and Business or Commercial Purpose equals 2, then Income generally should not be `NA`. |
| Q648 | Quality | Action Taken; ULI | If Action Taken equals 1, 2, 3, 4, 5, 7 or 8, the first 20 characters of the ULI should match the reported LEI. |
| Q650 | Quality | Interest Rate | If Interest Rate is not zero, it should generally be between 0.5 and 20. |
| Q636 | Macro quality | Action Taken; Total Number of Entries Contained in Submission | No more than 30% of the loans in the file should report Action Taken equals 4. |
| Q638 | Macro quality | Action Taken | The number of loans with Action Taken 1 should be at least 20% of the loans with Action Taken 1, 2, 3, 4, 5 or 6. |

A small demonstration file can fail macro quality edits because of its size. That is a confirmation step for the filer, not a file error.

### 3.7 IDs in the platform edits file that are not in the annual FIG

`2026EditsDescriptions.txt` and `2027EditsDescriptions.txt` also contain S307, V718 and Q604. S307 and V718 are about the calendar quarter. The annual FIG tables do not list these three IDs. Do not build them for the annual file. Which document defines them is NOT VERIFIED (the quarterly guide was not read in full).

## 4. Conditional rules that a builder often gets wrong

All rules in this section come from the 2027 FIG. Where the 2026 FIG is different, the text says so.

### 4.1 Action Taken and the fields that must be NA or Exempt

Action Taken codes: 1 originated; 2 approved but not accepted; 3 denied; 4 withdrawn; 5 closed for incompleteness; 6 purchased loan; 7 preapproval request denied; 8 preapproval request approved but not accepted.

| Field | Edit | Action Taken codes | Required value |
| --- | --- | --- | --- |
| Application Date (4) | V610-2 | 6 | `NA`. For all other codes, a date. |
| Preapproval (7) | V613 | 3, 4, 5, 6 | 2. For 7 and 8: 1. |
| Type of Purchaser (58) | V656-2 | 2, 3, 4, 5, 7, 8 | 0 |
| Rate Spread (59) | V657-2 | 3, 4, 5, 6, 7 | NA/Exempt |
| HOEPA Status (60) | V658-2 | 2, 3, 4, 5, 7, 8 | 3 |
| Credit Score and Name and Version of Credit Scoring Model, applicant (62, 64, 65) | V663 | 4, 5, 6 | Score 8888 or 1111; model 9 or 1111; text blank |
| Credit Score and Name and Version of Credit Scoring Model, co-applicant (63, 66, 67) | V664 | 4, 5, 6 | Score 8888 or 1111; model 9 or 1111; text blank |
| Reason for Denial: 1 (68) | V670 | 3, 7 | 1 to 9, or 1111 |
| Reason for Denial: 1 (68) | V670 | 1, 2, 4, 5, 6, 8 | 10, or 1111 |
| Total Loan Costs (73) | V672-6 | 2, 3, 4, 5, 7, 8 | NA/Exempt |
| Total Points and Fees (74) | V673-2 | 2, 3, 4, 5, 6, 7, 8 | NA/Exempt |
| Origination Charges (75) | V674-5 | 2, 3, 4, 5, 7, 8 | NA/Exempt |
| Discount Points (76) | V675-5 | 2, 3, 4, 5, 7, 8 | NA/Exempt |
| Lender Credits (77) | V676-5 | 2, 3, 4, 5, 7, 8 | NA/Exempt |
| Interest Rate (78) | V677-2 | 3, 4, 5, 7 | NA/Exempt |
| Prepayment Penalty Term (79) | V678-2 | 6 | NA/Exempt |
| Debt-to-Income Ratio (80) | V679-2 | 4, 5, 6 | NA/Exempt |
| Combined Loan-to-Value Ratio (81) | V681-2 | 4, 5, 6 | NA/Exempt |
| Property Value (88) | V688-2 | 4, 5 | NA/Exempt |
| Submission of Application (93) | V693 | 6 | 3 or 1111. Code 3 is only for Action Taken 6. |
| Initially Payable to Your Institution (94) | V694 | 6 | 3 or 1111. For Action Taken 1: 1, 2 or 1111. |
| Automated Underwriting System: 1 and Result: 1 (96, 102) | V704 | 6 | AUS 6 or 1111; Result 17 or 1111 |

Points to note:

- The lists are different for each field. A denied application (3) must have Rate Spread and Interest Rate NA/Exempt, but the edits permit a number in Debt-to-Income Ratio, Combined Loan-to-Value Ratio and Property Value.
- A withdrawn (4) or incomplete (5) application must have NA/Exempt in Debt-to-Income Ratio, Combined Loan-to-Value Ratio and Property Value, and 8888 with model 9 in the credit score fields.
- The FAQ says: if Action Taken is 4, 5 or 6, report 8888 in Credit Score of Co-Applicant or Co-Borrower and 9 in the co-applicant model field, "regardless of whether there is a Co-Applicant". Do not write 9999 and 10 there for these three codes.
- No validity edit makes the AUS fields "not applicable" for a denied, withdrawn or incomplete application. V704 is only for Action Taken 6.
- Total Loan Costs and Total Points and Fees: report one or the other, never two numbers (V672-2, V673-5). If neither applies, write `NA` in the two fields (FIG section 4.2.2).
- Discount Points and Lender Credits: `0` fails (V675-1, V676-1). If there are none on an originated loan, leave the field blank. If the requirement does not apply, write `NA`.
- Business or Commercial Purpose equals 1: Total Loan Costs, Total Points and Fees, Origination Charges, Discount Points, Lender Credits and Prepayment Penalty Term must be NA/Exempt (V672-5, V673-4, V674-4, V675-4, V676-4, V678-4). This applies to many loans of an agricultural lender.
- Open-End Line of Credit equals 1: Total Loan Costs, Origination Charges, Discount Points and Lender Credits must be NA/Exempt (V672-4, V674-3, V675-3, V676-3).
- Reverse Mortgage equals 1: Rate Spread, Total Loan Costs, Total Points and Fees, Origination Charges, Discount Points, Lender Credits, Prepayment Penalty Term and Loan Term must be NA/Exempt (V657-3, V672-3, V673-3, V674-2, V675-2, V676-2, V678-3, V682-2).
- The denial reason text field and code 9 go together (V671). The 2026 FIG has the same rule in two conditions.

### 4.2 No co-applicant

| Field | Value | Edit that links it |
| --- | --- | --- |
| Ethnicity of Co-Applicant or Co-Borrower: 1 (25) | 5; fields 26 to 29 blank | V631-4 |
| Ethnicity of Co-Applicant ... Collected on the Basis of Visual Observation or Surname (32) | 4 | V634 (5 and 4 go together, in the two directions) |
| Race of Co-Applicant or Co-Borrower: 1 (41) | 8; fields 42 to 45 blank | V638-4 |
| Race of Co-Applicant ... Collected on the Basis of Visual Observation or Surname (50) | 4 | V641 (8 and 4 go together, in the two directions) |
| Sex of Co-Applicant or Co-Borrower (52) | 5 | V650 |
| Sex of Co-Applicant ... Collected on the Basis of Visual Observation or Surname (54) | 4 | V650 (5 and 4 go together, in the two directions) |
| Age of Co-Applicant or Co-Borrower (56) | 9999 | FIG section 4.2.2 only. V721-2 permits 9999. No validity edit links 9999 to the other "no co-applicant" codes. |
| Credit Score of Co-Applicant or Co-Borrower (63) | 9999 | V666-2 |
| Co-Applicant or Co-Borrower, Name and Version of Credit Scoring Model (66) | 10 | V666-2 (9999 and 10 go together, in the two directions) |

- Exception: for Action Taken 4, 5 or 6, the co-applicant credit score is 8888 and the model is 9 (V664 and the FAQ). See 4.1.
- The applicant fields have no "no co-applicant" code. Code 5 in Ethnicity of Applicant or Borrower: 1 fails V628-1.
- The five ethnicity fields and the five race fields of the applicant are all for the first applicant. Do not put the co-applicant values there (FAQ).
- If there are two or more co-applicants, report only the first co-applicant (FIG section 4.2.2).
- Do not report the same ethnicity code or race code two times for one person (V628-3, V631-3, V635-3, V638-3).

### 4.3 Applicant that is not a natural person

The edits identify a non-natural person by three codes together: ethnicity 4, race 7, sex 4.

| Field | Value | Edit |
| --- | --- | --- |
| Ethnicity of Applicant or Borrower: 1 (19) | 4; fields 20 to 23 blank | V628-4 |
| Ethnicity ... Collected on the Basis of Visual Observation or Surname (31) | 3 | V630 |
| Race of Applicant or Borrower: 1 (33) | 7; fields 34 to 37 blank | V635-4 |
| Race ... Collected on the Basis of Visual Observation or Surname (49) | 3 | V637 |
| Sex of Applicant or Borrower (51) | 4 | - |
| Sex ... Collected on the Basis of Visual Observation or Surname (53) | 3 | V645 |
| Age of Applicant or Borrower (55) | 8888, if Action Taken is not 6 | V651-2 |
| Income (57) | `NA`, if Action Taken is not 6 | V655-1 |
| Credit Score of Applicant or Borrower (62) | 8888 (or 1111) | V668-1 |
| Applicant or Borrower, Name and Version of Credit Scoring Model (64) | 9 when the score is 8888 | V661 |
| Debt-to-Income Ratio (80) | NA/Exempt, if there is no co-applicant or the co-applicant is also a non-natural person | V680 |
| Automated Underwriting System: 1 and Result: 1 (96, 102) | 6 and 17 (or 1111), if there is no co-applicant or the co-applicant is also a non-natural person | V705 |

- The same rules apply to a non-natural co-applicant with the co-applicant fields: V633, V640, V649, V652-2, V655-2, V668-2.
- Income must be `NA` if the applicant or the co-applicant is a non-natural person (V655), also when the other person is a natural person.
- V680 and V705 do not apply when a non-natural applicant has a natural-person co-applicant.

### 4.4 Property address, state, county and census tract

- Street Address and City cannot be blank (V620, V621). Write the address, `NA` or `Exempt`.
- If Street Address is an address, then City, State and ZIP Code are also given and are not `NA` (V622).
- `Exempt` is permitted only in Street Address, City and ZIP Code, and only all three together (V709). State, County and Census Tract do not accept `Exempt`. They accept `NA`.
- State is a two-letter code or `NA` (V623). ZIP Code is five digits, or five digits, a hyphen and four digits (V624).
- County is the five-digit FIPS code: two digits for the state and three digits for the county. Keep the leading zero. Example from the FAQ: Baldwin County, Alabama is `01003`.
- Census Tract is eleven digits: the five-digit county code and the six-digit tract code, with no decimal point. Example from the FAQ: `01003020100`. Example from the FIG: county `06037`, tract `06037264000`.
- If County and Census Tract are both given, the first five digits of the tract are the county (V627).
- If State and County are both given, the county is in that state (V716).
- A given Census Tract must be a real tract for the filing year (V625-2). The FIG says to use the boundaries and codes in effect on January 1 of the calendar year of the register.
- The leading-zero rule ("do not add leading zeros") is not for County, Census Tract or ZIP Code. These are codes of a fixed length.
- Quality edits that touch the address (confirmation only): Q602 flags Street Address `NA` with City, State and ZIP Code given. Q603 flags a County with a population above 30,000 that has Census Tract `NA`. Q660 flags a Street Address that is longer than 100 characters, has certain symbols, or has only numbers or only letters.

### 4.5 Partial exemption codes (`Exempt` and 1111)

- The codes are for the 2018 HMDA Rule. The FIG says that rule is "for insured depository institutions and insured credit unions reporting transactions covered by a partial exemption".
- Whether a Farm Credit System lender can use the exemption codes is NOT VERIFIED. No document that was read names the Farm Credit System. The safe build writes no exemption code.
- Alphanumeric fields use `Exempt`. Numeric code fields use `1111`. The field list shows which fields accept which.
- Fields that never accept an exemption value: Application Date, Loan Type, Loan Purpose, Preapproval, Construction Method, Occupancy Type, Loan Amount, Action Taken, Action Taken Date, State, County, Census Tract, the ethnicity, race, sex and age fields, Income, Type of Purchaser, HOEPA Status, Lien Status, Total Units.
- Field 3 has no exemption code. An institution that does not report the ULI writes a NULI (V608-2).
- Data points with more than one field are exempt as a whole:

| Data point | Fields | Edit |
| --- | --- | --- |
| Property address | Street Address, City, ZIP Code all `Exempt` | V709 |
| Credit score | Fields 62, 63, 64, 66 all 1111; fields 65 and 67 blank | V710 |
| Reason for denial | Field 68 is 1111; fields 69 to 72 blank | V711 |
| Total Loan Costs or Total Points and Fees | Fields 73 and 74 both `Exempt` | V712 |
| Automated underwriting system | Fields 96 and 102 are 1111; fields 97 to 101 and 103 to 107 blank | V713 |
| Application channel | Fields 93 and 94 both 1111 | V714 |
| Non-amortizing features | Fields 84 to 87 all 1111 | V715 |

- Quality edits (confirmation only): Q646 flags each file that uses an exemption code. Q647 flags exemption codes when Federal Agency equals 7. Q656 flags 1111 in a field that accepts only `Exempt`. Q657 flags 1111 in a numeric field that has no exemption code. Q659 flags 888, 88888, 999 or 99999 in a field that accepts 8888 or 9999.
- V721: Age never equals 1111. V695-5 (2027 FIG only): the NMLSR ID is never 1111, 7777, 8888 or 9999.

### 4.6 Other links

- Preapproval equals 1 only with Loan Purpose 1 and Action Taken 1, 2, 7 or 8 (V612-2, V613-4). A multifamily, reverse mortgage or open-end record has Preapproval 2 (V614).
- Construction Method 1 (site-built) requires Manufactured Home Secured Property Type 3 and Manufactured Home Land Property Interest 5, or 1111 (V689-3, V690-3).
- Total Units less than 5 requires Multifamily Affordable Units NA/Exempt. `0` fails (V692-2).
- If Multifamily Affordable Units is a number: Income is `NA` (V654-2), Debt-to-Income Ratio is NA/Exempt (V679-3), Preapproval is 2 (V614-2), and the two manufactured home fields are "not applicable" or 1111 (V689-2, V690-2).
- Credit score 8888 and model 9 go together in the two directions (V661, V666-1).
- AUS 1 equals 6 and Result 1 equals 17 go together, with all other AUS and Result fields blank (V700).
- The number of AUS fields with a value equals the number of Result fields with a value (V696-3).
- Free form text fields: code 8 (credit model), code 9 (denial), code 5 (AUS) and code 16 (AUS result) each require their text field, and the text field requires the code (V662, V667, V671, V702, V703).

## 5. Transmittal sheet

### 5.1 Federal Agency code

The FIG (Table 1, field 12, and section 4.2.1) and the FAQ give six codes:

| Code | Agency |
| --- | --- |
| 1 | Office of the Comptroller of the Currency (OCC) |
| 2 | Federal Reserve System (FRS) |
| 3 | Federal Deposit Insurance Corporation (FDIC) |
| 5 | National Credit Union Administration (NCUA) |
| 7 | United States Department of Housing and Urban Development (HUD) |
| 9 | Consumer Financial Protection Bureau (Bureau) |

- **The code for a Farm Credit System institution: NOT VERIFIED.** The FIG, the FAQ, the tools pages, Regulation C section 1003.2 and the platform source do not name the Farm Credit System or the Farm Credit Administration. There is no code for the Farm Credit Administration.
- The FAQ gives two tips. "Select 7 - HUD for non-depository institutions that are not affiliated with a depository institution." "Do not select 9 - CFPB unless your institution is regulated by the CFPB or affiliated with an institution regulated by the CFPB."
- The FAQ refers to Appendix J of the "Getting It Right Guide" for the way to find the appropriate federal agency. That guide was not read.
- Regulation C section 1003.2(g) defines a depository financial institution as "a bank, savings association, or credit union" and a nondepository financial institution as "a for-profit mortgage-lending institution (other than a bank, savings association, or credit union)". Whether a Farm Credit System lender is a financial institution under this definition is NOT VERIFIED.
- Platform source: the parser accepts only the codes 1, 2, 3, 5, 7 and 9 in the file. A different code is a formatting error.
- The demonstration must label the agency code as an assumption of the fictional lender. Code 7 agrees with the first FAQ tip for a lender that is not a depository institution, but no document confirms it for the Farm Credit System. Q647 will flag exemption codes in a file with code 7.

### 5.2 Other transmittal sheet rules

- The row has 15 fields and begins with `1` (S300).
- Calendar Year is the filing year (S302). For data collected in 2027, write `2027`.
- Calendar Quarter is `4` for the annual file (V602).
- Total Number of Entries Contained in Submission is the number of LAR rows. The transmittal sheet row is not counted (S304, V606).
- The LEI in field 15 has 20 characters (V600). It is the same in each LAR row (S301). It is the LEI of the registered institution (S303).
- The FAQ says that an institution registers on the platform with its name, LEI, tax ID number, e-mail domain and agency code. Q303 (2027 FIG) compares Federal Agency and Federal Taxpayer Identification Number in the file with the registered values. In the 2026 FIG, Q303 also compares the LEI.
- Formats: telephone `999-999-9999` (V603); office state two letters (V604); office ZIP Code `12345` or `12345-1010` (V605); tax ID `99-9999999` (V607); e-mail address format (V717).
- Financial Institution Name cannot be only numerals and cannot be the LEI (V719).
- Use fictional contact data in the demonstration. Do not copy the example contact name or e-mail address from the FIG.

## Test cases that follow from the text

Each case gives the smallest set of values that decides the edit. Years are for a 2027 file unless the case says a different year.

| No. | Values | Edit | Result |
| --- | --- | --- | --- |
| 1 | ULI `10BX939C5543TQA1144M999143X38` (FIG example). The same string in mixed case, `10Bx939c5543TqA1144M999143X38`, is the Regulation C Appendix C example. | V609 | Pass. Remainder of the division by 97 is 1. |
| 2 | ULI `B90YWS6AFX2LGWOXJ1LDNIXOQ6O0000SLR6FSJJ5R89` (Check Digit API page, shown as not valid). | V609 | Fail. |
| 3 | Loan string `10Bx939c5543TqA1144M999143X` (Appendix C). Loan string `EILKZAIZF6TX4HB8ZDX33H` (Check Digit API page). | Check digit function | Check digits `38` and `54`. |
| 4 | ULI `10BX939C5543TQA1144M999143X39`. This case is derived from the algorithm. It is not an official example. | V609 | Fail. Remainder is 2. |
| 5 | Field 3 is `NA`. Field 3 is `Exempt`. | V608-2 | Fail for the two values. |
| 6 | Row 2 begins with `1`. | S300 | Fail. |
| 7 | Transmittal sheet LEI `10BX939C5543TQA1144M`. One LAR row has a different LEI in field 2. | S301 | Fail. |
| 8 | Total Number of Entries Contained in Submission is 3. The file has 2 LAR rows. | S304 | Fail. With the value 2: pass. |
| 9 | Two LAR rows are the same in all 110 fields. | S305 | Fail. |
| 10 | Two LAR rows have the same ULI. Action Taken is 1 in the two rows. | S306 | Fail. |
| 11 | Calendar Quarter is 1. Telephone is `(999) 999-9999`. Tax ID is `999999999`. | V602, V603, V607 | Fail for each. `4`, `999-999-9999` and `99-9999999` pass. |
| 12 | Action Taken 6, Application Date `20270105`. Action Taken 1, Application Date `NA`. | V610-2 | Fail for the two rows. Action Taken 6 with `NA` passes. |
| 13 | Action Taken Date `20280102`. Second row: Action Taken 3, Application Date `20270315`, Action Taken Date `20270301`. | V619-2, V619-3 | First row fails V619-2. Second row fails V619-3. |
| 14 | Denied application: Action Taken 3, Preapproval 2, Type of Purchaser 0, Rate Spread `NA`, HOEPA Status 3, Reason for Denial: 1 is 3, fields 69 to 72 blank, fields 73 to 78 `NA`. | V613, V656, V657, V658, V670, V672 to V677 | Pass. Change Interest Rate to `6.5`: V677-2 fails. Change Reason for Denial: 1 to 10: V670-1 fails. Change HOEPA Status to 2: V658-2 fails. |
| 15 | Withdrawn application: Action Taken 4, Debt-to-Income Ratio `NA`, Combined Loan-to-Value Ratio `NA`, Property Value `NA`, fields 62 and 63 are 8888, fields 64 and 66 are 9, Reason for Denial: 1 is 10. | V663, V664, V670, V679, V681, V688 | Pass. Change field 63 to 9999 and field 66 to 10: V664 fails. Change Debt-to-Income Ratio to `42.95`: V679-2 fails. |
| 16 | Originated loan, no co-applicant: fields 25, 32, 41, 50, 52, 54, 56, 63, 66 are 5, 4, 8, 4, 5, 4, 9999, 9999, 10. Fields 26 to 30 and 42 to 48 blank. | V631, V634, V638, V641, V646, V650, V666, V721 | Pass. Change field 32 to 3: V634 fails. Change field 66 to 9: V666 fails. |
| 17 | Originated loan to a non-natural person, no co-applicant: fields 19, 31, 33, 49, 51, 53 are 4, 3, 7, 3, 4, 3. Age 8888, Income `NA`, field 62 is 8888, field 64 is 9, Debt-to-Income Ratio `NA`, field 96 is 6, field 102 is 17. | V630, V637, V645, V651, V655, V661, V668, V680, V700, V705 | Pass. Change Age to 45: V651-2 fails. Change Income to `120`: V655-1 fails. Change Debt-to-Income Ratio to `38`: V680-1 fails. |
| 18 | Originated loan, Business or Commercial Purpose 2: Discount Points `0`. Second row: Total Loan Costs `2399.04` and Total Points and Fees `2399.04`. Third row: Business or Commercial Purpose 1 and Origination Charges `1200`. | V675-1; V672-2 and V673-5; V674-4 | All three rows fail. Discount Points blank passes. Total Loan Costs `2399.04` with Total Points and Fees `NA` passes. |
| 19 | Street Address `Exempt`, City `Anytown`. Second row: Street Address `456 W Somewhere Ave Apt 201`, City `NA`. Third row: County `06037`, Census Tract `01003020100`. Fourth row: State `CA`, County `01003`. | V709; V622; V627; V716 | All four rows fail. County `06037` with Census Tract `06037264000` and State `CA` passes V627 and V716. |
| 20 | Total Units 3, Multifamily Affordable Units `0`. Second row: Total Units 8, Multifamily Affordable Units `9`. Third row: field 96 is 1, field 97 is 2, field 102 is 1, field 103 blank. Fourth row: NMLSR ID `00064573`. | V692-2; V692-3; V696-3; V695 | All four rows fail. In the fourth row, eight digits fail V695-3 in the two years, and the leading zero fails V695-4 in 2027. NMLSR ID `123450` passes. |

Parser cases (platform source, see 2.3): a LAR row with 109 or 111 fields is a formatting error. A date `20270231` is a formatting error. These are not edits.

## Not verified

- A PDF file of the 2025, 2026 or 2027 FIG.
- A file name rule other than the `.txt` extension.
- A published character set rule. UTF-8 comes from the Online LAR Formatting Tool page and from the platform source.
- A published rule on a trailing delimiter. The behavior in 2.3 comes from the platform source.
- The Federal Agency code for a Farm Credit System institution, and whether such an institution is a HMDA financial institution.
- Whether a Farm Credit System institution can use the partial exemption codes or a NULI.
- Which document defines S307, V718 and Q604.
- The "Getting It Right Guide" and the Supplemental Guide for Quarterly Filers were not read.
