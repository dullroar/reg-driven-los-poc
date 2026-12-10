# What this proof of concept proves, and what it does not

This page is for a person who decides if this way of work is worth more money. Nothing here is legal advice. All data is fictional.

## 1. The claim

A lender with many regulatory duties can build a working loan origination system from the regulations. One specification gives the data, the rules, the deadlines, the notices, the gates and the screens.

"Working" means that fictional loans go from the first contact to a booked loan or a denial. It does not mean that the system is ready for real loans.

## 2. The proof

Run each command from the root of the repository. The figures are from checkpoint B on 2026-12-10. The [cycle 5 summary](../test-cases/results/cycle-5-summary.md) records the evidence and its limits.

| What | Number | Command |
| --- | --- | --- |
| Requirements | 225, with 194 built and 31 deferred | `python3 scripts/trace.py reqs --strict` |
| Rule and acceptance identifiers tracked by strict coverage | 153 of 153 | `python3 scripts/trace.py coverage --strict` |
| Applicability rules, deadlines, notices in the specification | 19, 38, 11 | `python3 scripts/trace.py ids` |
| Notice templates | 14 | `rg -c '^N-' data/reference/notices.csv` |
| Operations of the API | 163 | `python3 scripts/dev.py los api list` |
| Automated tests | 4,163 collected, before subtests | `python3 scripts/dev.py test --collect-only -q`, then `python3 scripts/dev.py check` |
| System test cases that pass | 52 of 52, with 2,432 API calls | `python3 test-cases/run.py` |
| Applications that the system test makes | 68. Among all 78, 5 are booked and 9 denied. | A, below |
| Applications of the demonstration | 28 | B, below |
| Job aids that a browser walk can run again | 7, plus the sample walk | `python3 scripts/dev.py run -- python tools/capture_screens.py --all` |

```bash
# A: after the system test, list its applications (10 of the 66 are seeded scenarios)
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
- **Questions are open.** The owner decided the four older system-test questions. Other issues remain in the [issue folder](./spec/issues/), including later valuation-revision authoring and creation of the annual HMDA reporting-year event.
- **Parts are not built.** `docs/spec/deferred.csv` lists 31 requirements with reasons, among them HMDA fields, CECL and Call Report items. The booked-principal report is not current exposure. The demo ratings are not a calibrated loss scale.
- **Regimes are set aside.** Item OI-10 names them: OFAC screening, the SAFE Act and NMLS, RESPA, the Military Lending Act, the Servicemembers Civil Relief Act and state law.
- **Some output is partial.** The Loan Estimate and the Closing Disclosure are summary sheets, not the official forms. The HMDA register data file can show gaps and pending edits. It is not a filing or platform validation.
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
| The regimes of OI-10 | The specification set them aside. Counsel must say which ones apply. |

Next, take the [20-minute tour](./demo-script.md) or [run the demonstration with Docker](./run-with-docker.md).
