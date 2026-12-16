# Regulatory reporting

This document is for a compliance reader. It says which reports the product makes, for whom and when. It also says how an examiner gets the proof for a regime with no filed report.

The data of the demonstration is fictional. Nothing here is legal advice. No lawyer and no compliance officer reviewed this document.

The words "to verify" show that the specification does not say. A compliance officer must find the answer before the institution uses the report.

## Where to look

Open the page **Compliance**. Its address is `/reports`, and its title is "Reports". The first table has 15 regime rows. A later table has two institutional rows. A program reads all 17 rows with the operation `reports.catalog`. The rows come from `data/reference/regulatory_reports.csv`.

> **Result vocabulary alignment:** The LOS screens use four summary marks (`In compliance`, `Attention`, `Out of compliance`, `Does not apply`). See the [RDD Playbook Result Vocabulary](https://github.com/dullroar/rdd-playbook/blob/main/playbook/templates/result-vocabulary.md#cross-suite-label-mapping-current-demonstrations) for how those marks map side-by-side to the canonical nine-state RDD vocabulary and to [compliance_poc](https://github.com/dullroar/compliance_poc) report statuses.

## Filed reports

Two report families use origination data. Neither page sends a filing.

| Report | Receiver | When | Citation | Page | Built |
| --- | --- | --- | --- | --- | --- |
| HMDA loan/application register | Appropriate federal agency, via the CFPB HMDA Platform for the annual file | March 1 for the year before, moved forward if it falls on a Saturday or Sunday (DL-32) | 12 CFR 1003.5(a)(1) | `/reports/hmda` | In part |
| Young, beginning and small farmers: counts and amounts of booked loans | Funding Farm Credit Bank or Agricultural Credit Bank. The bank aggregates and reports to FCA. | Annual. Follow the applicable annual instructions. | 12 CFR 614.4165 | `/reports/ybs` | In part |

### HMDA register

- The institution records each final action within 30 calendar days after the end of its quarter (DL-31, 12 CFR 1003.4(f)).
- A Compliance Specialist builds the rows of a quarter, corrects the problems and locks the register. A covered and consistent final action needs its own row and source history. An action kept out of the register needs an explicit exclusion with an author and a reason. An unresolved action cannot silently disappear into a lock (gate G-08).
- Reporters with at least 60,000 covered loans and applications in the prior year, excluding purchased covered loans, also report the first three quarters. [Regulation C reporting and interpretation](https://www.consumerfinance.gov/rules-policy/regulations/1003/5/).
- The institution keeps the annual register for 3 years after it sends it.
- The working answer for the demonstration is that the institution reports closed-end loans. It does not report open-end lines. This answer is open (OI-01).

Recording the exact row is separate from locking the quarter. An annual external submission can be recorded by reporting year with an evidence reference and submission time. It does not send anything or create the annual reporting-year event. See the [reporting-year event issue](./spec/issues/a16-hmda-reporting-year-event-production.md).

### The register file and its gaps

The product makes the register of one year as a text file. A Compliance Specialist or an Examiner downloads it from the page `/reports/hmda`. A program uses the operation `hmda.lar_file`.

**The demonstration does not produce a file ready to submit.** The screen calls its output the "register data file".

The product recognizes the 2026 and 2027 data years, both using guide version 1.0. It does not guess a layout for any other year. [2026 Filing Instructions Guide](https://ffiec.cfpb.gov/documentation/fig/2026/overview), [2027 Filing Instructions Guide](https://ffiec.cfpb.gov/documentation/fig/2027/overview).

- The first line is the transmittal sheet. It has 15 fields.
- Each next line is one register row of the four quarters. It has 110 fields.
- The character `|` separates the fields.

An open quarter requires a draft request. Only a Compliance Specialist can preview an open quarter that has rows. Locked quarters use the stored rows and do not change when application facts later change. The name still contains DRAFT for an open quarter, withheld values, gaps, failed checks or published syntactical or validity edits that have not run. Locking and filing review are separate.

The product distinguishes deliberate guide blanks and allowed codes from fields whose required evidence is missing. It does not invent a value or presume the institution qualifies for a partial exemption. The page and the operation name the field and the reason for each gap. A deferred field can also link to its requirement.

| Cause | Examples |
| --- | --- |
| The list `docs/spec/deferred.csv` defers the field. | Loan type, HOEPA status, purchaser type |
| The stored row does not establish the guide value. | An unsupported local code, missing address detail or ambiguous denial evidence |
| The configured institution or file evidence is missing. | Transmittal details or independent evidence of eligibility for an exemption |
| The role of the user does not read monitoring information. | Restricted applicant fields in the file of an Examiner |

When a Compliance Specialist makes the file, the access log records each read of monitoring information. No compliance officer approved this implementation for real filing.

The product runs named local checks and distinguishes their findings from edits that did not run. It does not run the complete guide edits or validate the file on the HMDA Platform.

### Young, beginning and small farmers

The report counts the loans of a period and adds their amounts. It does this for young, beginning and small farmers (requirement 104). It reads the values that the product stored when it booked each loan. A later change of a fact does not change the history (requirement 103). The report lists each loan that has no stored value.

The classification uses the actual loan date when recorded and the applicable dated parameters. Young is age 35 or younger. Beginning uses the recorded farming start year. A year alone cannot establish the exact anniversary. Small uses a gross cash farm income proxy. The newest statement does not by itself establish normal income. The institution adopts FCA guidance as policy. Open historical and entity questions remain in the [YBS evidence issue](./spec/issues/audit-ybs-classification-evidence.md).

The report covers booked loans within the LOS. FCA describes the funding-bank reporting route in its [report description](https://www.fca.gov/bank-oversight/report-descriptions).

## Regimes with no filed report

The directory does not model a separate filed report for the other regimes. The examiner reads the application records. An institution must assess its other filing duties separately.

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
| Real Estate Settlement Procedures Act (Regulation X) | to verify |
| Military Lending Act | to verify |

### How an examiner gets the proof

The proof is in two places.

- The **compliance dashboard** (`/compliance/dashboard`) shows one row for each application and one compliance mark for each regime. Select "All applications" to see each application. A red or yellow mark gives its reasons, with the rule and the citation.
- The **compliance file** of one application shows the rules, the facts, the deadlines, the sent notices and the decision. Its address is `/applications/<application ID>/compliance-file`. The examiner can print it.

The dashboard can show all regimes or one regime. Follow the corresponding report directory entry to the single-regime view. A program can read it with the operation `regimes.dashboard` and the query `regime`.

The RESPA and MLA entries record origination coverage and evidence, not periodic filings. A file can show an open MLA disclosure duty for one exact request and recipient. A fictional bureau indicator, a preview or an unresolved record is not actual safe-harbor or delivery proof.

The compliance file also separates scoped comparisons, missing evidence and checks that did not run. It compares the current HPML determination to its exact pricing fact version and, when available, a locked HMDA row for the same request and source. It compares an EV-16 occurrence to a loan consummation fact only when the event names the request and the request has one loan. It retains the event, loan and fact IDs and their times. An ambiguous source or unscoped legacy event is not run. It does not compare unrelated amounts or dates. A compliance mark is a summary that the institution chose. No regulation defines it.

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

The list `docs/spec/deferred.csv` holds these deferred HMDA requirements. Some have partial evidence paths, but the full fields or tests remain open.

| Requirement | Field or test |
| --- | --- |
| 106 | Preapproval indicator |
| 107 | Loan type |
| 110 | HOEPA status |
| 111 | Purchaser type |
| 113 | Automated underwriting system and its answer |
| 116 | Initially-payable indicator |
| 117 | Full reverse mortgage indicator. The exporter distinguishes supported values, unknown evidence and an evidenced guide blank. |
| 118 | Count of affordable multifamily units |
| 120 | Full exclusion tests. The product builds them in part. |

Requirement 119 maps supported cost and term data from Closing Disclosure evidence. The booked-home row and a denied row have automated coverage. Missing or unsupported evidence can still leave a gap. See the [cost evidence limits](./spec/issues/t10-hmda-cost-evidence-limits.md).

The register also keeps internal codes. The exporter maps a value only when the stored row establishes a supported guide value. A compliance officer must approve the mappings and resolve required gaps before real reporting.

### Regimes that the specification set aside

The product has no report and no compliance mark for the regimes below (OI-10).

- OFAC screening.
- SAFE Act registration.
- The Servicemembers Civil Relief Act.
- State law.
