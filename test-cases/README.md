# System test: plan and test cases

This folder holds the system test of the loan origination system. The test drives the product from the outside, through the HTTP API, with synthetic loan files that look like real ones. Use it to test the product again after each fix.

The unit, rule and acceptance tests in `tests/` test parts of the product. This test is different: it takes whole loan files through the workflow as a user does, and it tests the edges between the parts.

## Files

| File | What it holds |
| --- | --- |
| `README.md` | This plan and the catalog of test cases. |
| `run.py` | The runner. It makes a new database, starts the API, runs the cases and writes a result record. |
| `cases.py` | The test cases. Each case has an ID from the catalog below. |
| `cycle4_*.py` | The demo-correctness checkpoint cases and their shared-cost fixture. |
| `cycle6_consumer.py` | The Regulation X and Military Lending Act checkpoint cases. |
| `cycle8_trid_atr.py` | The TRID and ability-to-repay checkpoint cases. |
| `cycle10_audit_transfer.py` | The cross-regime examiner evidence integration cases. |
| `flows.py` | Steps that many cases share: take an application, clear a gate, fund and book a loan. |
| `data.py` | The synthetic personas: people, businesses, properties and loan terms. |
| `harness.py` | The HTTP client, the demonstration users and the record of checks. Standard library only. |
| `results/` | Reviewed summaries of findings for test cycles. Raw run records belong outside the repository. |

## How to run

Run each command from the root of the repository.

```bash
python3 test-cases/run.py                                   # all cases on a new database
python3 test-cases/run.py --only EC-13 EC-15                # some cases
python3 test-cases/run.py --report "$HOME/repo-work/reg-driven-los-poc/system-test/run.md"
python3 test-cases/run.py --url http://127.0.0.1:8000       # a server that runs already (no new database)
```

The runner needs `uv`, because it starts the API through `python3 scripts/dev.py`. The database is `var/system-test.sqlite3`. The runner deletes it and makes it again at the start of each run. The exit code is 0 only when all cases pass.

The cases run in the order of the catalog, on one database. HP-05 reads the loan that HP-01 booked. The other cases make their own applications.

For a fresh local system-test database, the runner adds fictional 30-year fixed APOR observations of 6.550 on July 5 and October 4, 2027, carrying forward the native March fixture solely for the dated Q3 and Q4 scenarios. They are not market observations. When using `--url`, the operator supplies the server and its reference data; the runner does not add these observations.

## How to test again after a fix

1. Run the cases that the finding names, for example `python3 test-cases/run.py --only EC-13`.
2. Run all cases, to find regressions.
3. Write the raw record outside the repository, for example under `~/repo-work/reg-driven-los-poc/system-test/`.
4. In the summary of findings, set the state of the finding to `fixed` and name the run record.

A check that fails because of a known finding is a correct result. Do not change the expected result to make a case pass. Change it only when the specification changes. Then name the specification change in the commit.

## Scope

In scope:

- The full path of a loan from the first contact to a booked loan, for a consumer home loan and for an agricultural loan.
- Representative rule boundaries, including RESPA AR-20, MLA AR-21 and ability-to-repay AR-22, with the relevant specification and acceptance cases as oracles. The HTTP cases do not claim to exercise every acceptance ID.
- The gates G-01, G-03, G-04, G-05, G-06 and G-08, the deadlines, the notices, the controls and the roles.
- The refusal of bad input, as `docs/api.md` describes it.

Out of scope:

- The screens. The screens call the same operations (see `docs/api.md`), so the API test covers their logic. A screen test is a separate task.
- Load, performance and security testing. The header `X-LOS-User` is not authentication.
- The legal correctness of the specification. No lawyer reviewed it.

## Approach

- **Black box.** The test calls the HTTP API only. It never reads the database and never imports the product. The runner uses the database exactly as `los load` makes it.
- **Oracle.** The expected result of each check comes from the specification (`docs/spec/`), the relevant acceptance tests in section 11 and the institution decisions (`docs/institution/decisions.md`). It does not come from what the code does.
- **The clock.** Each case sets the demonstration clock (`clock.set`) to a known date. 2027-03-01 is a Monday.
- **A check does not stop the case.** A failed check is recorded, and the case goes on. A failed step that the next steps need stops the case.
- **Workarounds are visible.** When a case must go around a finding to test the steps after it, the case records the failed check first, then the workaround, with the finding ID in the text.

## Test data

All data in `data.py` is synthetic. It is made to look real, so that a reviewer sees realistic files, and so that the rules run on realistic values.

| Kind | Rule |
| --- | --- |
| Names | Common names in central Iowa. No person or business is real. Some names have marks, an apostrophe or a hyphen on purpose. |
| Places | Real towns, counties, county FIPS codes and ZIP codes, so that the territory rule reads real codes. Street names and house numbers are made up. |
| Social Security numbers | Area 900 to 999 with a group from 01 to 49. Such a number is never issued, and it is not a valid ITIN. |
| Employer identification numbers | Prefix 07. The IRS does not assign it. |
| Money and rates | Realistic for 2027: home loans from 151,000 to 400,000; farm loans from 74,000 to 3,000,000; rates near the APOR table. |

Do not add real personal data. The repository check `security.personal-data` scans for some kinds, but not all.

### Personas

| Persona | Who | Loan | Cases |
| --- | --- | --- | --- |
| `LINDQVIST` | Marcus and Danielle Lindqvist, married, Ames | Rural home purchase in Colo (Story County), 285,000, 6.375 percent, 30 years | HP-01, HP-05 |
| `HARTWIG` | Hartwig Prairie Grain, LLC, Rolfe (Pocahontas County); owners Karl (60 percent) and Brenda (40 percent) | Operating loan for 2027 crop inputs, 425,000 | HP-02 |
| `VANDER_PLOEG` | Gerald Vander Ploeg, Jewell (Hamilton County) | 80 acres with the farmhouse, 250,000 and 600,000 | HP-03, EC-05 |
| `REINHOLT` | Dale Reinholt, cow-calf, Guthrie Center | Livestock and operating loan, 380,000, denied | HP-04 |
| `HALVORSON` | Jessica Halvorson, nurse | Small house in Slater, 198,500 | EC-01, EC-07, EC-08, EC-11 |
| `CASTANEDA` | Luis Castañeda | Acreage near Woodward, 176,000 at the HPML line | EC-02 |
| `BRANDT` | Cody Brandt, born 1991-06-15, Ogden | Used combine, 86,500 | EC-03 |
| `TWIN_RIVERS` | Twin Rivers Agri-Holdings, Inc., Fort Dodge; 27,500,000 exposure | Operating loan, 3,000,000 then 2,500,000 | EC-04 |
| `ECKHOFF` | Marilyn Eckhoff, part-time farmer, cash-rents her land | 80 acres near Stanhope, value moved across the thresholds | EC-05 |
| `PETERSEN` | Shawna Petersen, Bayard | Feeder cattle, 165,000, denied | EC-06 |
| `AMUNDSON` | Wesley Amundson | A telephone application with bad input | EC-09 |
| `SCHROEDER` | Devin Schroeder, Boone | Livestock, 74,000, withdrawn | EC-10 |
| `PRAIRIE_HOLLOW` | Elise Brennan, orchard near Iowa City (outside the territory) | 95,000 | EC-12 |
| `OYEN` | Brian Oyen, Des Moines River bottom near Stratford, zone AE | 400,000 | EC-13 |
| `KIM_DELGADO` | Rachel Kim-Delgado, Kelley | 212,000, around Independence Day 2027 | EC-14 |
| `OSTRANDER` | Nathan Ostrander, Marshalltown | 70,000 machinery and 50,000 family living | EC-15 |
| `DAHL` | Kristin Dahl, Iowa Falls | 210,000, incomplete | EC-16 |
| `JEPSEN` | Mark Jepsen, Adel | 540,000, counteroffer of 450,000 | EC-17 |
| `NGUYEN`, `OBRIEN` | Nguyễn Thị Hương and Seán O'Brien-Müller | 151,000 in Maxwell | EC-19 |

## Catalog of test cases

"Spec" names the specification IDs that give the expected result. HP is a happy path. EC is an edge case.

| ID | Title | Spec | Expected result |
| --- | --- | --- | --- |
| HP-01 | Consumer rural home purchase, two applicants, to a booked loan | AR-01 to AR-19, DL-01, G-03, G-05, G-06, AT-01 | AR-01 consumer, AR-03 covered, AR-05 not HPML, AR-10 rural home. DL-01 due Thu 2027-03-04. Each gate clears with the act that its blocker names, including joint intent. The loan is booked. The snapshot holds the booked rate. The event log holds EV-01 to EV-18 in order. |
| HP-02 | Agricultural operating loan to a family LLC with owner guarantors, to a booked loan | AT-06, AR-03, AR-09, DL-24, 006, 044 | Reg Z exempt, EIR required, no DL-01, no Loan Estimate can go out. G-05 needs N-04 and the signing authority of the LLC. The officer can record that each owner owns the LLC (`POST /parties/{party_id}/relationships`), and AR-14 then reads the owners. The loan is booked. |
| HP-03 | Farm real estate purchase with the farmhouse | AT-07, AR-02, AR-07, DL-13 | AR-02 dwelling, AR-07 applies, N-03 due Thu 2027-03-04, monitoring information not requested. |
| HP-04 | Denied loan: notice controls and a timely credit review | AT-16, AT-17, G-04, CD-1, section 7.3 | A denial for an unmet standard needs no exception. N-01 waits for a second user to confirm the reasons; the denier can not confirm them. A request on day 30 is timely. A meeting too soon is refused. Meeting notice due 2027-05-17, decision due 2027-07-01. |
| HP-05 | HMDA register for 2027Q1 | AT-19, G-08 | A loan officer can not read the register. The register holds the HP-01 loan and not the agricultural loan. The HP-01 row is valid. A locked quarter can not be built again. |
| EC-01 | Rural home at the population line | AR-10, 12 CFR 613.3030 | 2,500 eligible, 2,501 ineligible. |
| EC-02 | HPML at the line | AT-08, AR-05 | APOR 6.550. APR 8.050 is HPML. 8.049 is not. A rate as a JSON fraction is refused. |
| EC-03 | Young farmer on the 36th birthday | AT-10, AR-14 | Closing 2027-06-14: YBS. Closing 2027-06-15: not YBS. |
| EC-04 | Lending limit | AT-12, AR-15, G-03, IC-1 | 27,500,000 + 3,000,000 is over the limit and G-03 blocks. + 2,500,000 is at the limit and passes. An underwriter can not approve 2,500,000. |
| EC-05 | Valuation type at the thresholds | AT-14, AR-13 | Cash-rented farm: 250,000.00 valuation; 250,000.01 and 1,000,000.00 licensed or certified; 1,000,000.01 certified. A 600,000 farm purchase repaid from crops is exempt: valuation. |
| EC-06 | Credit review request on day 31 | AT-16 | Not timely. The status stays denied. No committee task. |
| EC-07 | Fees before the Loan Estimate | AT-21, G-01 | Appraisal fee blocked; the blockers name EV-05 or EV-06. A credit report fee is allowed. |
| EC-08 | Monitoring information privacy | AT-22, MI-2 | The underwriter is refused and sees no value. The log holds the refused attempt. Only compliance reads the log. |
| EC-09 | Bad input | `docs/api.md` | 401 with no user or an unknown user, 403 for the wrong role, 400 for an unknown field, bad JSON or a fraction, 422 for a bad code, a negative amount, an impossible date or a future date of birth, 404 for an unknown ID. `Unknown` stays `Unknown`. |
| EC-10 | Acts out of order (includes the withdrawal) | section 6.1 | Decision before completion, consummation before approval, acceptance with no commitment and review with no denial are refused. After a withdrawal, the application can not be completed or withdrawn again. |
| EC-11 | Separation of duties | IC-2, IC-7 | The user who asks for an override can not approve it, and a loan officer can not. The proposer of a parameter change can not approve it. The seed has a second administrator. |
| EC-12 | Applicant wholly outside the territory | AR-12, DL-33, G-03 | AR-12 board policy required. G-03 blocks until the basis is on file, then not. |
| EC-13 | Flood zone AE, designated loan | AT-15, AR-16, DL-27 to DL-29 | AR-16 designated loan, coverage 250,000, escrow required. G-05 names the flood conditions. N-07 can go out. A 150,000 policy does not meet the requirement. With N-06, N-07 and a 250,000 policy, DL-27 to DL-29 are met. |
| EC-14 | Independence Day 2027 (Sunday, observed Monday 07-05) | section 7.1, DL-01, DL-02, CAL-2 | DL-01 (BD-G) skips the observed day: due Wed 2027-07-07. LE mailed Thu 07-01: presumed receipt Mon 07-05 and earliest consummation Fri 07-09 (BD-P counts the Saturday and the observed day). |
| EC-15 | A purpose edit makes consumer use primary | AT-20, AR-01, AR-03, OI-07 | With mixed purposes AR-01 needs an analysis. After the allocation moves to 75 percent family use, the old analysis does not still decide. With a new analysis AR-01 is consumer and AR-03 covered. |
| EC-16 | Incomplete application | DL-09, N-02 | An empty list of missing items is refused. N-02 goes out and lists the missing items. |
| EC-17 | Counteroffer not accepted | DL-10 | The counteroffer needs an exception (it is an offer of credit). After the expiry the daily job closes it, and it can not be accepted. |
| EC-19 | Names with marks, an apostrophe and a hyphen | 003 | The names come back unchanged, and a search finds each part. |

EC-18 (withdrawal) is a part of EC-10.

### Role cases

RC is a case of the job roles, the credit bureau, the scored decision or the compliance marks. The expected results come from the specification, the institution decisions P-13 to P-16 (`docs/institution/decisions.md`) and the role matrix (`plans/archive/role-pilot/reference/role-matrix.md`).

| ID | Title | Spec | Expected result |
| --- | --- | --- | --- |
| RC-01 | The customer service representative enters an application | P-13 | The product refuses the representative for pricing, "mark complete" and a condition event. The loan officer prices and completes. |
| RC-02 | The appraiser and the appraisal order | P-13, 12 CFR 614.4250(a)(7) | The appraiser completes the appraisal for the evaluator of the order. A user with no link to the evaluator is refused. The appraiser can not complete the order of another evaluator, and is refused on the credit request, the scorecard and the decision. The order shows no loan amount. |
| RC-03 | The examiner | P-13, MI-2 | Each `POST` operation of `GET /operations` refuses the examiner, but `feedback.record`. The reads pass. The monitoring values are refused, and the access log holds the attempt. |
| RC-04 | A scored approval | AR-18, DL-30, P-14, P-15 | The bureau report has the source `third_party`. The scorecard recommends `approve`. A user with authority records a scored approval. AR-18 gives the credit score disclosure. G-05 blocks for DL-30 until the disclosure goes out. The loan is booked. |
| RC-05 | A scored denial | AR-17, 3.11, P-14, P-15 | The reasons are specific. The notice of action holds the score, its range, the key factors and the bureau, marked "(fictional)". AR-17 gives `content_required`. |
| RC-06 | The compliance marks | DT-1, DL-01, P-16 | A missed Loan Estimate gives "out of compliance". An `indeterminate` rule gives "attention", then "in compliance" after the fact arrives. For an agricultural loan, Truth in Lending "does not apply". |
| RC-07 | The work lists and the application number | 001, P-13 | Each of two loan officers sees only their own applications. Each application number is unique and has the form `A-<year>-<four digits>`. |

The personas of the role cases are in `data.py`: `THORSEN`, `MEIER`, `SORENSEN` (score 765), `VOSS` (score 540), `HAUGEN` and `BAKKE`. Each one buys a small house in Slater for 198,500. The last three digits of the tax ID choose the score of the fictional credit bureau.

### Demo-correctness checkpoint cases

These cases cover the eight findings and owner decisions D-2 to D-10 for the first checkpoint. A controlled acceptance test or a real browser walk supplies evidence for boundaries the HTTP client alone cannot demonstrate. The [cycle 4 summary](./results/cycle-4-summary.md) identifies those boundaries. No case makes an external filing.

| ID | Scope | Expected result |
| --- | --- | --- |
| DC-F01 | HMDA property use | Personal loan purpose does not remove the agricultural-property exclusion. Unknown HMDA property use is not a reportable finding. |
| DC-F02 | Valuation copy timing | An ordinary late waiver does not shorten the wait. A valid Regulation B waiver does not remove the independent HPML duty. The API does not author the positive clerical-revision scenario. |
| DC-F03 | Score notice scope | Evidence belongs to an identified consumer and credit request. Another consumer or request cannot use it. |
| DC-F04 | FCA borrower rights | A covered consumer request can have borrower rights without an EIR duty. Documented receipt starts the review clock. |
| DC-F05 | Flood coverage over three buildings | Three insurable buildings of 100,000 securing one 150,000 loan do not each require the full loan amount. The total and building-level proof hold across insertion orders. |
| DC-F06 | Application completeness | A party and a credit request are both required to mark an application complete. This is separate from TRID's six facts. |
| DC-F07 | Annual HMDA reporting calendar | An annual official weekend due date moves to Monday. External evidence is retained by year. It is not a submission or a public year-end trigger. |
| DC-F08 | Time and evidence | UTC instants and repeated-hour offsets are distinct. Compliance and Examiner receive the same exact reasons. The browser separately proves formatted time and keyboard navigation. |
| DC-D02 | HPML with pending appraisal facts | The threshold establishes HPML independently of missing facts about the second appraisal. |
| DC-D03 | Joint applicant intent | A late statement does not prove joint application. The bounded demo exception does not falsify the evidence or remove the closing check. |
| DC-D04 | HMDA quarter lock | An unresolved final-action determination blocks the quarter. Correct evidence permits the lock and later fact updates cannot change the stored row. |
| DC-D05 | Appraisal type and repayment source | A consumer loan without a business exemption can determine the evaluation type while separate income-capacity evidence remains incomplete. |
| DC-D06 | Stale purpose analysis | The allocation edit needs a named reassessment. A fresh analysis reruns coverage without changing the original TRID application event. |
| DC-D07 | Closing duties after denial or withdrawal | Preserve existing evidence while ending future obligations when there is no resulting extension. The controlled cases prove the historical missed and reversal branches. |
| DC-D08 | Flood escrow exceptions | An exempt association policy does not end escrow for a required borrower policy. Missing evidence of the exemption leaves review open. |
| DC-D09 | Older follow-ups | YBS includes an eligible consumer producer. Real report receipt and scoped reasons-request and delivery acts leave their own evidence. Controlled acceptance tests also exercise seed authority and locked source versions. |
| DC-D10 | Shared closing costs and recurring duties | Allocated charges reconcile and spare the separate closing. Another physical building opens exactly one distinct duty that cannot use the first building's proof. |
| DC-R13 | Override refusal | The requester cannot refuse the request. A second authorized user can refuse it. The reason, reviewer and time remain in history, the original outcome remains effective, and later approval is refused. |

### Credit structure checkpoint cases

The [cycle 5 summary](./results/cycle-5-summary.md) records the run and its limits.
The five cases use the ordinary API and the original 47 cases are unchanged.

| ID | Scope | Expected result |
| --- | --- | --- |
| CB-02 | Scoped guarantee | Only the documented covered amount is attributed. Stale evidence requires review, disallowed spouse requirements are refused, and ending the guarantee preserves its history. |
| CB-03 | Office and actual originator | Staff assignment does not substitute for transaction involvement. The fictional Q4 lock has the correct NMLSR identifier at position 95 in the annual draft and preserves it after later changes. |
| CB-04 | Local activity classification | A sourced class is needed for the offer. The $425,000 booked loan changes the activity bucket and total by the same amount. A later live correction does not change the booking record or report. |
| CB-05 | HVCRE reclassification | The $2 million project is booked at 150%. An insufficient finding is refused. The authorized later EV-20 records the evidence and the supported new class and current weight without changing the booking record. |
| CB-06 | Nominal grade and scoped assessment | The catalog has grades 1–14. Grade 11 persists only with the required authority, and the nominal class does not establish the actual class or a facility loss tier. |

### Consumer origination checkpoint cases

| ID | Scope | Expected result |
| --- | --- | --- |
| CC-01 | Covered purchase mortgage | Documented Regulation X coverage and integrated disclosures coexist with the independently triggered open counseling duty. |
| CC-02 | Agricultural operating credit | The same request's documented agricultural purpose establishes the Regulation X exemption. |
| CC-03 | Covered borrower and MAPR above 36 percent | Exact tractor plus unrelated cash allocations and a fictional documented active-duty order establish the modeled coverage. The offer at 36.01 percent is refused for the MAPR cap. No statutory safe harbor is claimed. |
| CC-04 | Covered member on a dwelling-secured loan | The exact positive dwelling lien excludes this request from the MLA even with retained active-duty evidence. |

### TRID and ability-to-repay checkpoint cases

| ID | Scope | Expected result |
| --- | --- | --- |
| CT-01 | Tolerance refund | A $100 estimated fee becomes $250. Actual consummation locks a $150 cure. The recorded refund and corrected disclosure meet DL-07a. |
| CT-02 | Odd final payment | The dated $5,000 advance and 24 monthly payments give an APR of 10.50 percent to two decimal places. |
| CT-03 | Corrected Closing Disclosure | An added prepayment penalty requires a new wait. Receipt on March 2 makes DL-06 due March 5. |
| CT-04 | Debt-to-income ratio | Verified income and recorded debt give a 35.00 percent ratio. The calculation remains available on the request. |
| CT-05 | Ability to repay and portfolio QM | A balloon loan is non-QM. Verified evidence supports a separate analyst conclusion that the borrower can repay. |

### Audit transfer integration cases

The [cycle 10 summary](./results/cycle-10-summary.md) records the synthetic HTTP evidence and its limits.

| ID | Scope | Expected result |
| --- | --- | --- |
| C10-01 | One booked request, multiple regimes | Regulation Z and HPML determinations coexist; the pricing fact agrees with independent lineage and the consummation event agrees with the loan fact. Without a locked Q2 register, the HMDA comparison remains not run. |
| C10-02 | Incomplete examiner file | The same request names missing RESPA transaction-basis evidence; unavailable consummation and locked-register comparisons stay not run, with no invented conflict. |

## Entry and exit criteria

- Entry: `python3 scripts/dev.py check` passes on the branch under test.
- Exit for a test cycle: each case ran, each failed check has a finding in the summary, and each finding has a severity and a state.
