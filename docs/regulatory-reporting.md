# Regulatory reporting

This document is for a compliance reader. It says which reports the product makes, for whom and when. It also says how an examiner gets the proof for a regime with no filed report.

The data of the demonstration is fictional. Nothing here is legal advice. No lawyer and no compliance officer reviewed this document.

The words "to verify" show that the specification does not say. A compliance officer must find the answer before the institution uses the report.

## Where to look

Open the page **Compliance**. Its address is `/reports`, and its title is "Reports". The first table has one row for each regime. A program reads the same rows with the operation `reports.catalog`. The rows come from `data/reference/regulatory_reports.csv`.

## Filed reports

For two regimes, the lender sends a report that comes from origination data.

| Report | Receiver | When | Citation | Page | Built |
| --- | --- | --- | --- | --- | --- |
| HMDA loan/application register | to verify | Each year by March 1 for the year before (DL-32) | 12 CFR 1003.5(a)(1) | `/reports/hmda` | In part |
| Young, beginning and small farmers: counts and amounts of loans | to verify | For each reporting period. The date is to verify. | 12 CFR 614.4165 | `/reports/ybs` | Yes |

### HMDA register

- The institution records each final action within 30 calendar days after the end of its quarter (DL-31, 12 CFR 1003.4(f)).
- A Compliance Specialist builds the rows of a quarter, corrects the problems and locks the register. The lock needs a complete row or a documented exclusion for each final action (gate G-08).
- Only a very large reporter must also report each quarter. The specification sets the limit at 60,000 covered loans and applications.
- The institution keeps the annual register for 3 years after it sends it.
- The working answer for the demonstration is that the institution reports closed-end loans. It does not report open-end lines. This answer is open (OI-01).

The register is built in part. The product does not send it to a receiver. The section "What the product does not make" gives the other limits.

### The register file and its gaps

The product makes the register of one year as a text file. A Compliance Specialist or an Examiner downloads it from the page `/reports/hmda`. A program uses the operation `hmda.lar_file`.

**A file with gaps cannot be filed.** The file of this product has gaps. The screen calls it the "register data file".

The layout comes from the Filing Instructions Guide for data of 2027 (Version 1.0, November 2026).

- The first line is the transmittal sheet. It has 15 fields.
- Each next line is one register row of the four quarters. It has 110 fields.
- The character `|` separates the fields.

The product makes the file only when the four quarters of the year are locked. A draft is possible before that. The name of a draft has the word DRAFT. Only a Compliance Specialist can make a draft of an open quarter that has rows.

The product invents no value. A field with no value stays empty. The page and the operation give the list of gaps, with the field number, the name and the reason. For a deferred field, the page links to the requirement, which gives the reason. A field is a gap when it is empty in one line or more. These are the main causes.

| Cause | Examples |
| --- | --- |
| The list `docs/spec/deferred.csv` defers the field. | Loan type, HOEPA status, cost fields |
| The register does not keep the field. | Property address, credit score, reasons for denial, loan term |
| The product has no code list for the value. | Ethnicity and race |
| The guide has no code that is equal to the value. | Loan purpose "refinancing"; sex "not provided" |
| The register does not say enough. | Two or more applicants; rate spread of a loan that is not higher-priced |
| The role of the user does not read monitoring information. | Sex and age in the file of an Examiner |

The codes are in `data/reference/hmda_fig_codes.csv`. No compliance officer confirmed them. When a Compliance Specialist makes the file, the access log records each read of monitoring information.

The product does not run the edit checks of the guide.

### Young, beginning and small farmers

The report counts the loans of a period and adds their amounts. It does this for young, beginning and small farmers (requirement 104). It reads the values that the product stored when it booked each loan. A later change of a fact does not change the history (requirement 103). The report lists each loan that has no stored value.

The specification says that the exact words of the age test and the experience test are not checked.

## Regimes with no filed report

The other regimes have no filed report. The examiner reads the application records.

| Regime | Receiver |
| --- | --- |
| Truth in Lending and TRID (Regulation Z) | to verify |
| Higher-priced mortgage loan | to verify |
| Equal credit opportunity (Regulation B) | Farm Credit Administration |
| Fair credit reporting | to verify |
| Flood insurance | Farm Credit Administration |
| FCA disclosure and borrower rights | Farm Credit Administration |
| Eligibility and scope of financing | Farm Credit Administration |
| Chartered territory | Farm Credit Administration |
| Collateral evaluation | Farm Credit Administration |
| Lending limit | Farm Credit Administration |
| High volatility commercial real estate | Farm Credit Administration |

### How an examiner gets the proof

The proof is in two places.

- The **compliance dashboard** (`/compliance/dashboard`) shows one row for each application and one compliance mark for each regime. Select "All applications" to see each application. A red or yellow mark gives its reasons, with the rule and the citation.
- The **compliance file** of one application shows the rules, the facts, the deadlines, the sent notices and the decision. Its address is `/applications/<application ID>/compliance-file`. The examiner can print it.

The dashboard shows all regimes together. It does not yet show one regime alone. A program can read one regime with the operation `regimes.dashboard` and the query `regime`.

A compliance mark is a summary that the institution chose. No regulation defines it.

## Other reports and lists

These are not reports to a regulator of one regime.

| Report | Who uses it | When | Citation | Page |
| --- | --- | --- | --- | --- |
| Report to the board: overrides and exceptions | The board of the institution | At the frequency that the policy sets (IC-6) | 12 CFR 614.4150(e) | `/reports/board` |
| Overrides and exceptions | The institution | When the institution needs it | None | `/reports/overrides` |
| Retention list | The institution | When the institution needs it | 12 CFR 1002.12(b); 12 CFR 1026.25 | `/reports/retention` |

The retention list shows the records that are past their disposal date. The product deletes nothing. A lawyer must set the final periods (OI-14).

## Monitoring information

The monitoring information is restricted. Only a Compliance Specialist reads the values. The page records each view and each refused attempt on the access log.

## What the product does not make

### FCA Call Report

The product does not make the FCA Call Report or the capital reports. These reports need the general ledger, and the product has no ledger feed. The product stores some values at booking, for example the Call Report category and the risk weight. The requirements 215, 216, 218, 221 and 223 to 225 are deferred.

The product also does not measure CECL expected credit loss.

### HMDA fields

The list `docs/spec/deferred.csv` holds these HMDA fields, which the product does not build.

| Requirement | Field or test |
| --- | --- |
| 106 | Preapproval indicator |
| 107 | Loan type |
| 110 | HOEPA status |
| 111 | Purchaser type |
| 113 | Automated underwriting system and its answer |
| 114 | NMLSR identifier of the mortgage loan originator |
| 116 | Initially-payable indicator |
| 117 | Reverse mortgage indicator |
| 118 | Count of affordable multifamily units |
| 119 | Cost fields that come from the disclosures |
| 120 | Full exclusion tests. The product builds them in part. |

The register also keeps the internal codes of the product. The register file gives the codes of the HMDA Filing Instructions Guide for some fields only. A compliance officer must supply the other codes and confirm all codes before a real report.

### Regimes that the specification set aside

The product has no report and no compliance mark for the regimes below (OI-10).

- OFAC screening.
- SAFE Act registration.
- RESPA.
- The Military Lending Act and the Servicemembers Civil Relief Act.
- State law.
