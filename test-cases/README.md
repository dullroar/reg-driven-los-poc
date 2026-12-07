# System test: plan and test cases

This folder holds the system test of the loan origination system. The test drives the product from the outside, through the HTTP API, with synthetic loan files that look like real ones. Use it to test the product again after each fix.

The unit, rule and acceptance tests in `tests/` test parts of the product. This test is different: it takes whole loan files through the workflow as a user does, and it tests the edges between the parts.

## Files

| File | What it holds |
| --- | --- |
| `README.md` | This plan and the catalog of test cases. |
| `run.py` | The runner. It makes a new database, starts the API, runs the cases and writes a result record. |
| `cases.py` | The test cases. Each case has an ID from the catalog below. |
| `flows.py` | Steps that many cases share: take an application, clear a gate, fund and book a loan. |
| `data.py` | The synthetic personas: people, businesses, properties and loan terms. |
| `harness.py` | The HTTP client, the demonstration users and the record of checks. Standard library only. |
| `results/` | One result record for each test run, and one summary of findings for each test cycle. |

## How to run

Run each command from the root of the repository.

```bash
python3 test-cases/run.py                                   # all cases on a new database
python3 test-cases/run.py --only EC-13 EC-15                # some cases
python3 test-cases/run.py --report test-cases/results/<date>-run.md
python3 test-cases/run.py --no-env-fix                      # the product exactly as the seed loads it
python3 test-cases/run.py --url http://127.0.0.1:8000       # a server that runs already (no new database)
```

The runner needs `uv`, because it starts the API through `python3 scripts/dev.py`. The database is `var/system-test.sqlite3`. The runner deletes it and makes it again at the start of each run. The exit code is 0 only when all cases pass.

The cases run in the order of the catalog, on one database. HP-05 reads the loan that HP-01 booked. The other cases make their own applications.

## How to test again after a fix

1. Run the cases that the finding names, for example `python3 test-cases/run.py --only EC-13`.
2. Run all cases, to find regressions.
3. Write the record: `--report test-cases/results/<date>-run.md`.
4. In the summary of findings, set the state of the finding to `fixed` and name the run record.

A check that fails because of a known finding is a correct result. Do not change the expected result to make a case pass. Change it only when the specification changes. Then name the specification change in the commit.

## Scope

In scope:

- The full path of a loan from the first contact to a booked loan, for a consumer home loan and for an agricultural loan.
- The rules AR-01 to AR-19 at their boundaries, with the acceptance tests of the specification (section 11) as the oracle.
- The gates G-01, G-03, G-04, G-05, G-06 and G-08, the deadlines, the notices, the controls and the roles.
- The refusal of bad input, as `docs/api.md` describes it.

Out of scope:

- The screens. The screens call the same operations (see `docs/api.md`), so the API test covers their logic. A screen test is a separate task.
- Load, performance and security testing. The header `X-LOS-User` is not authentication.
- The legal correctness of the specification. No lawyer reviewed it.

## Approach

- **Black box.** The test calls the HTTP API only. It never reads the database and never imports the product. The one exception is the test environment fix ENV-1 below.
- **Oracle.** The expected result of each check comes from the specification (`docs/spec/`), its acceptance tests (AT-01 to AT-22) and the institution decisions (`docs/institution/decisions.md`). It does not come from what the code does.
- **The clock.** Each case sets the demonstration clock (`clock.set`) to a known date. 2027-03-01 is a Monday.
- **A check does not stop the case.** A failed check is recorded, and the case goes on. A failed step that the next steps need stops the case.
- **Workarounds are visible.** When a case must go around a finding to test the steps after it, the case records the failed check first, then the workaround, with the finding ID in the text.

## Test environment fix ENV-1

A database loaded from the seed has two gaps that stop the denial path (finding SYS-D03):

1. The reference data has no parameter `institution_address`. Notice N-01 needs it. The API can not add a new parameter.
2. The seed has one administrator. A parameter change needs a second one (IC-7).

So the runner writes two rows into the new database before it starts the server: the parameter `institution_address` and a second administrator `u-test-admin2`. This is the fix that `docs/spec/issues/h09-headless-scenario-notice-of-action-address.md` asks for. Case EC-11 still reports the gap. `--no-env-fix` runs without the fix.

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
| `ECKHOFF` | Marilyn Eckhoff, retired, cash-rents her land | 80 acres near Stanhope, value moved across the thresholds | EC-05 |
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
| HP-02 | Agricultural operating loan to a family LLC with owner guarantors, to a booked loan | AT-06, AR-03, AR-09, DL-24, 006, 044 | Reg Z exempt, EIR required, no DL-01, no Loan Estimate can go out. G-05 needs N-04 and the signing authority of the LLC. The officer can record that each owner owns the LLC. The loan is booked. |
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

## Entry and exit criteria

- Entry: `python3 scripts/dev.py check` passes on the branch under test.
- Exit for a test cycle: each case ran, each failed check has a finding in the summary, and each finding has a severity and a state.
