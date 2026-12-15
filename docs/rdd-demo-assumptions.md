# Joined demonstration assumptions

This is an offline proof of concept using synthetic loan records. A recorded
native outcome covers its evaluated inputs and rule version. Reviewers can
correct the interpretations below before production use. Foundation 1.1 and
the consumer lockfiles remain the source of tested settings and dates.

| Area | Evidence and interpretation | Demonstration treatment and review needed |
| --- | --- | --- |
| APOR | FFIEC compares the disclosed APR with the published table for the comparable product and rate-set date. The fixtures scheduled after the available publication window cannot cite a future observation. [FFIEC table and calculator](https://ffiec.cfpb.gov/tools/rate-spread) · [FFIEC methodology](https://ffiec.cfpb.gov/tools/rate-spread/methodology) | For a fixed loan, a verified whole-year contractual term and amortization come from loan terms. The table product has independent provenance and uses the wire code `ref-apor-fixed-<years>-year`. The native reader checks the products and dates. Incomplete, stale or unsupported future APOR evidence holds. A separately labeled synthetic table input can exercise boundaries without supplying a published observation. |
| HPML and ATR thresholds | The 2027 small-loan appraisal exemption amount is $35,500. The 2027 General QM dollar tiers are published separately. [2027 appraisal final rule](https://www.govinfo.gov/content/pkg/FR-2026-11-30/pdf/2026-24344.pdf) · [2027 General QM annual adjustments](https://www.govinfo.gov/content/pkg/FR-2026-12-10/html/2026-25165.htm) | Use the installed annual rows and the selected loan event. Keep rate-spread, escrow, appraisal and local controls separate. Amounts alone cannot prove eligibility, an appraisal exception, receipt or a timely act. A source snapshot outside an evaluated date leaves that setting under review. |
| YBS | FCA guidance describes the age, experience and normally generated farm-income classifications and uses original loan making. [FCA YBS FAQ](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers) · [Revised Bookletter 40](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf) | The $350,000 boundary is strict. A date range and documented origination are separate facts. Planned date selection is provisional. Report incomplete normal-year or ownership evidence separately and retain the Young hold because the exchange excludes birth dates and age. A classification describes the reporting category and supplies no credit approval. Counsel and the program owner should review entity and joint-obligor attribution. |
| Borrower rights | The designation rule starts its 180-day period on the designation date and treats actual sale separately. [GovInfo Part 617](https://www.govinfo.gov/content/pkg/CFR-2025-title12-vol7/xhtml/CFR-2025-title12-vol7-chapVI-subchapB.html) | The bounded dated reader and the retained boundary holds stand until a paired case has actual designation and sale evidence. Formal legal notice and the local courtesy are distinct. The current wire lacks evidence for every formal recipient and record, and a free-text alternate policy supplies no per-borrower act. |
| Flood escrow and RESPA | The Farm Credit flood-escrow asset test is strictly below $1 billion on either of two preceding year ends and has a separate historical-practice condition. Regulation X's lender volume test uses more than $1 million and is one route to its federal connection. [Farm Credit flood escrow rule](https://www.ecfr.gov/current/title-12/section-614.4935) · [CFPB Regulation X definitions](https://www.consumerfinance.gov/rules-policy/regulations/1024/2/) · [CFPB coverage and exemptions](https://www.consumerfinance.gov/rules-policy/regulations/1024/5/) | Keep the tests, scopes and dated source windows separate. A purchased building's classification, lender history, approved lender identity, phase and transaction scope still require native records. A March 2027 fixture date supplies none of those facts. |
| FCRA | The 2024 codification of permissible purposes is pinned. Applicable law on the event date and the consumer's actual purpose, use and access evidence are separate. [GovInfo 15 U.S.C. § 1681b](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681b.htm) | Preserve actual recorded purpose evidence and hold unsupported dates and receipt histories. Do not infer an allowed purpose from a credit score or the existence of a report. |
| Reconciliation | A candidate receipt inventories path, semantic digest and occurrence count. A fixture replay reports deterministic behavior for its named inputs. | Scope every comparison by the same duty, subject, stage, effective date and source version. A skipped or unmatched slot stays visible. A native issue heading marked applied does not alone close a suite issue. |

Request references are derived with a local key and kept opaque on the wire.
The runtime and test harness use local processes, isolated synthetic databases
and explicit source versions. Published government authorities are inputs to
the dated interpretation, and an operator-supplied synthetic fact is labeled
as such in the scenario. The demo does not file a report, send a notice, change
a loan or call a narrative provider when reading a joined review.

The [captured FFIEC benchmarks](../data/review/rdd-apor-benchmarks.json)
record the raw response and its SHA-256 digest for two 30-year fixed
date probes. The October 7, 2026 lock-date probe returns 7.370 percent,
effective October 5 by the published weekly method. The December 10
probe returns 7.280 percent, effective December 7 by the same method.
The API returns the spread for a constant 10.00 percent probe APR.
No application values were supplied. The effective date and the
actual collection timestamp remain separate.

Normal-year income requires the producer's reconciled cash receipts
before expenses. An accrual return, net farm income or incomplete
tax worksheet stays review evidence until the accountant can trace
the cash amounts and identify overlaps. The USDA statistical measure
provides accounting context, and the FCA guidance controls the YBS
classification used here. [USDA farm income and finances](https://www.ers.usda.gov/topics/farm-economy/farm-sector-income-finances/farm-business-income)
· [IRS Schedule F instructions](https://www.irs.gov/instructions/i1040sf).

For required written consumer disclosures, electronic delivery
depends on the applicable consent and access conditions. Keep a
later withdrawal, the version served and any paper path distinct.
The PoC does not clear these duties from an email address or a
generic consent flag. [Cornell Legal Information Institute, 15 U.S.C. § 7001](https://www.law.cornell.edu/uscode/text/15/7001).

## Reproduce the recorded proof

Use the exact Compliance revision named in the receipt you want to replay.
The checkout needs an isolated Python environment and the same Foundation
1.1 release as LOS. Set `RDD_REVIEW_ROOT` to that checkout,
`RDD_REVIEW_PYTHON` to its interpreter and `RDD_REVIEW_REVISION` to
the full revision. Each checker verifies the revision and lock.

From the LOS plan worktree, run:

```sh
python3 scripts/verify_rdd_join.py --live-local --scope poc --check-record
python3 scripts/verify_rdd_join.py --live-local --scope portfolio --check-record
python3 scripts/dev.py run -- python scripts/verify_rdd_browser.py --check-record
python3 scripts/dev.py run -- python scripts/verify_rdd_march.py --check-record
```

The browser commands use installed Playwright Chromium. Every replay
uses a fresh synthetic database. The scoped PoC uses the documented
extended-lock fixture. The portfolio uses normal LOS booking and
notice operations. [Joined HTTP and native rule witness](../test-cases/results/cycle-11-poc-summary.md)
· [Domain matrix](../test-cases/results/cycle-11-poc-matrix.csv)
· [Browser witness](../test-cases/results/cycle-11-poc-browser.md)
· [Native joined portfolio](../test-cases/results/cycle-11-portfolio-summary.md).

## March 2027 booked scenario

For the March synthetic scenario, assume the current source-checked
numeric values continue through March 31 unless the release has an
applicable verified value. The Foundation projection preserves the
original dates, units and conditions. It contains 108 numeric entries.
The ordinary registry and its dated source records stay authoritative
for ordinary review. The projected entries are assumptions and can
give an incorrect result if a regulation, interpretation or source changes.

Use the existing fictional HP-01 rural home purchase. It records its
valuation and disclosure evidence, approval, executed terms, closing
and funding through the normal operations on a disposable database.
The earlier positive HPML and YBS witness uses a separately staged
loan. The two fixtures have different names, terms, dates and purposes.

Project the observed December 10, 2026 30-year fixed value of
7.280 percent to the March 1, 2027 fixture week. LOS pricing uses it
in the disposable database, which replaces the original fictional
6.550 table entry for this run. Independent review enables the same
projected value explicitly for the booked request. The projected
value has a distinct identity and derived evidence. It carries the
observation forward without claiming that FFIEC published a March
value. Both review screens display the scenario label. A future
observation can change the spread and the classification.
[FFIEC APOR requirements](https://ffiec.cfpb.gov/tools/rate-spread/requirements)
· [CFPB Regulation Z HPML classification](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/).

The Foundation projection also carries the last checked 180-day BRR
designation period, 30-day Regulation B completed application interval,
and 15 percent FCA direct lender borrower limit. The Compliance
diagnostic runs them with separately identified synthetic inputs.
Its March findings describe the assumed thresholds and the supplied
loan facts. The designation day counts as day 1 in the synthetic BRR
case. The last included date has 179 elapsed days. If unsold, the
first date outside the period has 180 elapsed days. Ordinary review
keeps its separate timing hold. Missing facts still hold comparisons.
[Borrower rights, 12 CFR § 617.7015](https://www.law.cornell.edu/cfr/text/12/617.7015)
· [CFPB Regulation B notifications](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/)
· [FCA direct lender limits, 12 CFR § 614.4353](https://www.law.cornell.edu/cfr/text/12/614.4353).

[Booked March witness](../test-cases/results/cycle-11-march-booked.md)
· [Domain results](../test-cases/results/cycle-11-march-booked.csv).

## Application receipt and counteroffer

The synthetic mortgage records intake, the six items that trigger the disclosure,
the credit decision, delivery of the counteroffer, acceptance and closing as
separate acts. Intake and the sixth item may share a calendar date. The reviewer
keeps their different source identities and reserves the Regulation B
complete-application clock for independently evidenced completeness.
Counteroffer acceptance establishes acceptance of the offered terms. TRID's
released review input requires the consummation date. A file with confirmed
six-item receipt that has yet to close shows a pending input and sends no
substitute consummation date.
The synthetic portfolio's accepted counteroffer lowers requested principal
from $285,000 to $284,000. The offered-terms repayment review records the lower principal.
The electronic Loan Estimate uses recorded assertions for each fictional
recipient and the send is made through the local demonstration workflow.
The independent review preserves the evidence limitation for electronic consent.
[Portfolio evidence](../test-cases/results/cycle-11-portfolio-summary.md).
[CFPB Regulation Z application definition](https://www.consumerfinance.gov/rules-policy/regulations/1026/2/)
· [CFPB Regulation B definitions](https://www.consumerfinance.gov/rules-policy/regulations/1002/2/)
· [CFPB Regulation B notifications](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/).


The separate D01 witness uses a synthetic completed application and a written
counteroffer for one identified recipient. It binds the request version,
decision, notice and recipient to recorded LOS events. The standalone prompt
evaluator assesses same-day dispatch separately from the recipient's later
attested actual receipt; it does not assess legal notice compliance or prove
receipt by every recipient. Its UTC calendar days agree with the local dates
in this fixture. Its evidence interface is standalone and is not part of the
joined 1.1 exchange.

The LOS-only D02 witness records an N-05 written send and then a separate
attested receipt for one synthetic borrower. On the sealed 2026-12-07 source
date, the modeled business-purpose case identifies one formal recipient and
records the notice as met. On March 3, 2027, the fictional lender courtesy is
met but legal scope remains unknown because the sealed authority does not
establish that later date. The receipt does not establish a signed designation
for multiple borrowers or change the formal scope. A separate D01 witness
records the credit decision; these are different cases.

The separate D17 witness records a synthetic underwriter conclusion tied to
the application documents, calculation and reviewed mortgage terms. The LOS
decision operation holds a proposal increased by one cent for another terms
review, then accepts and books the originally reviewed terms. The native ATR
review receives no debt inventory, total obligations or DTI from that record;
the native ATR slot is unavailable because its fractional input path is not
proved. This does not prove
a complete tradeline inventory or establish a universal DTI cutoff.

### Booked sole-producer experience

The fictional operating loan uses March 1 intake and March 4 actual
consummation. Its intake precedes adoption of the revised rate-review notice
policy. The workflow applies the existing transition rule, records the written
notice, and completes the ordinary approval and booking. The file models
$480,000 of prior-year gross revenue for the separate Regulation B notice
classification. The farm financial statement supplies $412,000 of fictional
prior-year crop sales. Neither amount establishes a normal-year YBS finding.

The baseline synthetic signed attestation places the start between March 5
and March 25, 2017. Every date falls within ten years of the actual original
loan making. The changed date range runs from March 2 through March 5 and
straddles the boundary. A third otherwise identical booking omits the
attestation. The legacy start year remains available on the file in every
variant. It cannot substitute for the dated source. The review receipt
records the same origination and subject evidence on both sides. The YBS
exchange gives no birth date, age, or qualifying income assessment.
[FCA YBS FAQ](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)
· [FCA Bookletter 40](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf)
· [CFPB Regulation B notifications](https://www.consumerfinance.gov/rules-policy/regulations/1002/9/).

The separate D06 age witness reevaluates the actual booked LOS rule before and
on the fictional borrower's next birthday. Both evaluations use the loan's
original consummation date and retain the Young result; the paired native
Young result remains unable to determine because neither age nor birth date
is sent. This is a one-sided timing witness, not agreement on the Young
classification. The LOS statement total is not a signed normal-year
assessment: completed-year availability, unique income sources and any
required projection and independent approval remain unproved.

The fictional lender's P-5 starting values for Young age, Beginning tenure
and Small income are loaded from its released January 2024 adoptions. The
dated rule uses the projected values at the loan transaction date. Mutating
any one release value changes that parameter alone in the loaded LOS
reference data. This supports lender policy selection and leaves each
borrower's facts and cross-system eligibility separately reviewable.

### Direct owner inventory

The D07 fixture treats the documented direct ownership of the booked LLC
as the source of both voting rights and beneficial ownership. The separate
source rows record each percentage and producer status. The fixture uses
a synthetic signed inventory with an application-linked document and
a retained content hash. The recording act is a staff attestation.
The paired reader classifies the exact inventory at original loan making,
using the lender's dated ownership thresholds. In the ambiguity variant
the recorded control uncertainty gives a distinct hold. Without the
inventory, otherwise recorded ownership shares do not establish
completeness. A later change to an owner fact or source document leaves
the earlier inventory unusable for the current projection. Owner
experience, age and qualifying farm income still need their own evidence.
The inventory addresses reporting attribution, with no change to credit
eligibility or approval. [FCA YBS FAQ, question 4](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers).

### Disclosure clock across the July 2026 holiday

The D19 fixture uses July 4, 2026 as the legal holiday and models the
lender's July 3 office closure separately. The precise Closing Disclosure
clock counts July 3. The ordinary lender-open clock omits July 3 when the
fixture records the closure. The calendar-day count includes both days.
Both native implementations reproduce the date boundary for the July 7
synthetic closing. The changed delivery misses the interval. A separately
modeled June 30 mailing presumes July 3 receipt, and an omitted Closing
Disclosure leaves the result open. The observed-office alternative changes
the Loan Estimate's creditor-open clock. This is a controlled comparison
of the two calendars with the same dates and explicit closure evidence.
It supplies no actual mailing or delivery event for a real loan.
[CFPB Regulation Z business days](https://www.consumerfinance.gov/rules-policy/regulations/1026/2/).

The default LOS reference check matches the legal-date column against all
three annual rows in the pinned Foundation projection, covering 2026 through
2028. The March scenario assumes that the statutory dates continue as
published. An observed-office date stays separate, and a proposed release
that changes a legal date needs a matching native reference before it passes
projection. The normal booked witness records separate actual Loan Estimate
and Closing Disclosure receipts and verifies the Closing Disclosure wait in
the paired reviewer. Multiple disclosure versions still need lineage.
[CFPB comment 2(a)(6)-2](https://www.consumerfinance.gov/rules-policy/regulations/1026/interp-2/).

### Restricted monitoring context

The D23 synthetic home application records a written monitoring request.
The fixture records applicant refusal and the mode and presence details
through the ordinary monitoring operation. A visible video applicant is
handled in the in-person context. With no values and no documented visual
observation, the associated reporting fields remain held. The otherwise
matching non-video case can use the applicable no-information status.
The first co-applicant is separately recorded as absent. No monitoring
answer is created for any applicant in this fixture. The audit shows
that underwriting reads are denied. The joined request commitment stays
identical after the restricted records are added.
[CFPB Regulation B monitoring](https://www.consumerfinance.gov/rules-policy/regulations/1002/13/)
· [CFPB Regulation C Appendix B](https://www.consumerfinance.gov/rules-policy/regulations/1003/b/).

### Separate QM and escrow evidence

The local D09 escrow evidence writer also checks the released policy
separating QM from the escrow exception assessment. It checks the act
and planned event dates. A changed or missing active value holds
the evidence act. The stored exemption and independent-review snapshots
keep their existing shape, and the policy supplies no QM finding or
escrow exemption.

### Optional county-limit review

The default package remains Foundation 1.1. The isolated 1.3 package at
`1f6aa433e96fdeaa911f3300664a39a3198b8d1a` adds bounded state and county
FIPS for HPML. It binds those fields to the recorded one-unit count, rate
date, and county limit selected from the 2027 FHFA workbook. No street
address is included. The normal booked one-unit HP-01 case uses 19169
and its actual published $855,400 limit. A missing selection or a newer
property fact leaves the optional exchange on its earlier wire path.

Two separate $875,000 synthetic Colorado applications used a modeled
9.280 percent APR and the projected March 7.280 percent APOR. The actual
applications stopped at the territory record check, and 08013 also
lacked the required interior-inspection evidence. A disposable scaffold
then exercised the review input with a two-point spread. The workbook
limits were $885,500 for 08013 and $862,500 for 08031, so the native
pricing rule applied in the first case and did not apply in the second.
This proves the scoped pricing branch. Both higher-balance closings
remain unproved. [FHFA published limits](https://www.fhfa.gov/data/conforming-loan-limit)
· [CFPB Regulation Z § 1026.35(a)](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/#35-a).

### Separate flood determination and insurance evidence

The D12 booked fixture records a same-building community determination and
a completion event tied to the active occurrence, linked document, and
fact versions. It retains the actual bounded NFIP policy and its current
recorded coverage fingerprint. The maximum for the single residential
building uses a recorded insurable value and the December 10, 2026 NFIP
cap carried into the explicitly marked March scenario. The building and
pledged-contents amounts stay separate.

No standard-form content inspection or funding-time balance observation
is recorded in this fixture. A same-day balance figure without an exact
event link stays outside review. The native result remains held on
determination and coverage evidence.
[Farm Credit Administration flood insurance guidance](https://www.fca.gov/bank-oversight/guidance-faqs/flood-insurance).
