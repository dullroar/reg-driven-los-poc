# What this proof of concept proves, and what it does not

This page is for a person who decides if this way of work is worth more money. Nothing here is legal advice. All data is fictional.

## 1. The claim

A lender with many regulatory duties can build a working loan origination system from the regulations. One specification gives the data, the rules, the deadlines, the notices, the gates and the screens.

"Working" means that fictional loans go from the first contact to a booked loan or a denial. It does not mean that the system is ready for real loans.

RESPA and the Military Lending Act are modeled for origination. A documented mortgage and lender establish a Regulation X route without removing the independent counseling duty. The MLA tests distinguish the exact borrower and request, block supported rates above 36 percent, and record scoped disclosure evidence. A preview or fictional bureau indicator is not proof of delivery or a statutory safe harbor.

## 2. The proof

The numerical table below is a historical checkpoint, not the current tree's
acceptance result. The [March synthetic witness](../test-cases/results/cycle-11-march-booked.md)
records 141 HTTP assertions and five browser role checks for one booked case.
The separate [scoped witness](../test-cases/results/cycle-11-poc-summary.md) covers
HPML and YBS on another case. Full joined comparison and reader coverage remain open.

The dashboard has 15 live regime IDs. An earlier source audit covered 18 sibling regimes and a separate cross-regime auditor. These counts measure different catalogs. The report directory API returns 17 rows: 15 regime rows and two institutional rows. The screen shows those groups in separate tables. HMDA and YBS are the two report families. Both remain partial.

The examiner file separates a supported same-source conflict, missing evidence and a check that did not run. It compares the current HPML determination with its exact retained pricing fact and, when eligible, with a locked HMDA row for the same request and source version. It also compares one scoped consummation event with its single loan fact, retaining the event, loan and fact IDs and their times. Ambiguous or unscoped records leave the check not run. These comparisons support evidence review. The file retains determination and deadline context so a reader can follow the underlying versioned records.

Run each command from the repository root to refresh its measurement; the table values are historical. The joined synthetic system test and its evidence limits are in the [cycle 10 summary](../test-cases/results/cycle-10-summary.md).

An earlier checkpoint recorded 4,947 collected tests and 68 HTTP cases with 3,326 API calls. Those figures are historical. See the [cycle 9 summary](../test-cases/results/cycle-9-summary.md).

A later YBS checkpoint passed 26 catalog tests, 5,203 other tests and 23 subtests. Its 68 HTTP cases made 3,341 API calls, and its prepared demonstration had 29 applications. These are also historical results.

| What | Number | Command |
| --- | --- | --- |
| Requirements | 240, with 213 built and 27 deferred | `python3 scripts/trace.py reqs --strict` |
| Rule and acceptance identifiers tracked by strict coverage | 218 done | `python3 scripts/trace.py coverage --strict` |
| Applicability rules, deadlines, notices in the specification | 22, 45, 18 | `python3 scripts/trace.py ids` |
| Notice templates | 21 | `rg -c '^N-' data/reference/notices.csv` |
| Operations of the API | 214, including 154 used by screens | `python3 scripts/dev.py los api list`, `python3 scripts/check_api_parity.py` |
| Automated tests | 26 catalog tests, 5,207 other tests and 23 subtests passed | `python3 scripts/dev.py check` |
| System test cases that pass | 70 of 70, with 3,483 API calls | `python3 test-cases/run.py` |
| Applications after the system test | 99, including 7 booked and 12 denied | A, below |
| Applications after loading the demonstration | 29 total, including 19 added by the demonstration | B, below |
| Job aids that a browser walk can run again | 7, plus the sample walk | `python3 scripts/dev.py run -- python tools/capture_screens.py --all` |

```bash
# A: after the system test, list its applications
python3 scripts/dev.py los api call applications.list --user u-comp --db var/system-test.sqlite3
# B: make the demonstration, then list its applications
python3 scripts/dev.py los demo --prepare-only
python3 scripts/dev.py los api call applications.list --user u-comp --db var/demo.sqlite3
```

"Done" means that an item has code and a test with its ID. An acceptance test needs only the test. A "built" requirement has code or data with its ID, and not each one has its own test. These marks are claims of the developers. [traceability.md](./traceability.md) shows each one.

### What a tester of each role can do

Each role has a [job aid](./job-aids/README.md) that a browser tool can run on a new demonstration.

| Role | What the tester does |
| --- | --- |
| Loan Officer | Takes and prices an application, gives the Loan Estimate, orders a valuation and can record a supported guarantee through the API. |
| Customer Service Representative | Enters an application, gets a fictional credit report and sends notices. |
| Credit Analyst | Reads the scorecard, writes the credit narrative and records a decision with reasons. |
| Appraiser | Records a value and certifies independence, without the amount asked. |
| Compliance Specialist | Reads the compliance dashboard, approves an override and builds the HMDA register. |
| Examiner | Follows a determination to its facts and citation, reads original booked principal by activity, and changes no credit data. |
| Approver, Closer, funding roles, Administrator | Approve, close, fund and book a loan. An Approver can record an evidenced HVCRE reclassification through the API. An Administrator can move the demonstration clock and change a parameter. |

## 3. What it does not prove

- **No lawyer reviewed it.** No lawyer and no compliance officer reviewed the specification, the code or the working answers of the institution.
- **Questions are open.** The [issue folder](./spec/issues/) records source, policy and evidence limits, including normal YBS income, the complete lending-limit exposure inventory, territory institutions, monitoring inquiries and cross-regime comparisons. An unmodeled check is not evidence of compliance.
- **Parts are not built.** `docs/spec/deferred.csv` lists requirements with reasons, among them HMDA fields, CECL and Call Report items. The booked-principal report is not current exposure. The demo ratings are not a calibrated loss scale.
- **Regimes still set aside.** The product does not screen OFAC, verify SAFE Act registration or licensing, apply the Servicemembers Civil Relief Act, or determine state-law obligations. The lender identification fields do not verify NMLS registration.
- **The origination models have boundaries.** RESPA servicing is outside the proof. The MLA evidence records do not authenticate documents or prove an actual Department or nationwide-bureau check. The supported closed-end payment and fee evidence differs from a complete open-end servicing calculation.
- **Documents and acts need corroboration.** Recorded electronic agreements and disclosure evidence do not authenticate their sources or prove a real delivery. Legacy evidence may need review.
- **Some output is partial.** The Loan Estimate and the Closing Disclosure provide modeled disclosure content. They do not use the layout of the official forms. Some conditional content needs more evidence, as the open issues explain. The HMDA register data file can show gaps and pending edits. It is not a filing or platform validation. The YBS report counts booked LOS loans, not an entire annual portfolio filing.
- **No real connection.** There is no link to a credit bureau, flood vendor, document store, signature service or general ledger. The credit bureau is a fictional simulator.
- **No authentication.** A person chooses a user and gives no password. Tax IDs are not encrypted. Do not open the product to a network or enter real data.
- **No load test, security test or test by real staff.** A tool and software agents followed the job aids.

A test shows that the code does what the developers read in the specification. It does not show that the reading is correct.

## 4. What a team does next

To adapt the product to one institution:

1. Review the specification with counsel. Check first the items that it marks as not verified.
2. Replace each working answer in [institution/decisions.md](./institution/decisions.md), for example the territory and the scorecard limits.
3. Change the role labels in `data/reference/roles.csv` and the terms in `data/reference/terms.csv`.
4. Change the role matrix: each operation in `src/los/operations/` names the roles that can call it.
5. Add authentication, encryption, document storage and connections to other systems. See [extending.md](./extending.md).
6. Test the screens with the people who do the work.

A team must not remove or weaken a "must do" of the specification, the duties of class M. They include legal deadlines and notices. The gates, the separation of duties and the limits on monitoring information also stay. If a duty looks wrong, write an issue and get a decision from counsel.

## 5. What this project refused to build, and why

The project refused each item that does not help a tester of one role, a compliance reader or a developer.

| Not built | Why the proof does not need it |
| --- | --- |
| Real connections to other systems | Each one needs a contract and private data. A simulator or a record shows where it fits. |
| Authentication, single sign-on, full branch and team administration | Each institution has its own. The demo records the originating office separately from the staff assignment. |
| A portal for applicants, electronic mail, text messages, a mobile layout | The proof is about the work of the staff. |
| Loan servicing, the general ledger, the Call Report, CECL | They are outside origination. |
| A pricing engine | The Loan Officer enters the rate. Pricing is a business choice. |
| A workflow designer or a form designer | Data and small functions are easier to read and check. |
| OFAC, SAFE Act licensing and registration, the Servicemembers Civil Relief Act and state law | These regimes remain outside the proof. Counsel must say which ones apply. |

Next, take the [20-minute tour](./demo-script.md) or [run the demonstration with Docker](./run-with-docker.md).
