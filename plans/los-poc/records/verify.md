# Verification record

Date: 2026-12-04.
Branch: `step/los-poc/g07-verify`. Base commit: `d45bb90`.
This step changed no code. It ran each check and wrote this record.

## Gate commands

| Command | Result |
| --- | --- |
| `python3 scripts/dev.py check` | Lint clean. 1804 tests passed in 121 s. |
| `python3 scripts/check_catalog.py` | 342 attributes, 30 entities, 60 code sets. 0 problems. |
| `python3 scripts/check_parameters.py` | 0 problems. |
| `python3 scripts/check_rule_reads.py` | 19 rule files. 0 problems. |
| `python3 scripts/check_issues.py --closed` | 65 issue files. 0 problems. |
| `python3 scripts/trace.py coverage --strict` | total 129: 129 done. |
| `python3 scripts/trace.py reqs --strict` | total 225: 32 deferred, 193 done. |
| `python3 scripts/spec_sync.py check` | ok: the record of 2026-12-04 (push) matches the specification. |
| `python3 scripts/check_docs.py walkthrough` | 0 problems. |
| `python3 scripts/check_docs.py reader` | 0 problems. |
| `python3 scripts/check_ci.py` | 0 problems. |
| `python3 scripts/check_api_parity.py --docs` | operations: 103; used by the screens: 97; with an API test: 103. 0 problems. |
| `python3 scripts/check_context.py` | build_indexes, check_plan, check_links, scan_secrets and repo.forbidden-artifacts: all ok. |

The command `test -s plans/los-poc/records/verify.md` passes when this file exists.

## Clean-database run

The database was `var/verify.sqlite3`. It was deleted after the run.

| Command | Result |
| --- | --- |
| `dev.py los init-db --db var/verify.sqlite3` | 56 tables, 29 views. |
| `dev.py los load --db var/verify.sqlite3` | 310 code values, 10 users, 108 seed rows. |
| `dev.py los daily --db var/verify.sqlite3 --today 2027-03-02` | 0 deadlines missed, 0 incomplete applications closed, 0 counteroffers expired, 0 escalation tasks. |

Web application, with the test client on this database. The user was the loan officer `u-officer`.

| Request | Status |
| --- | --- |
| `POST /sign-in` | 303 (redirect, cookie set) |
| `GET /` | 200 |
| `GET /applications` | 200 |
| `GET /applications/s01-app-1` | 200 |
| `GET /trace` | 200 |
| `GET /spec` | 200 |

Product with no screens, on the same database:

| Command | Result |
| --- | --- |
| `dev.py los api call system.health --db var/verify.sqlite3` | status 200, `{"status": "ok"}` |
| `dev.py los api call applications.list --user u-officer --db var/verify.sqlite3` | status 200, 10 applications |
| `dev.py los api list` | 103 operations |

## Counts

- Tests: 1804 passed.
- Requirement IDs in the trace table: 225. 193 done, 32 deferred.
- Coverage items: 129, all done.
- Deferred IDs: 32. Their numbers are 027, 028, 038, 041, 106, 107, 110, 111, 113, 114, 116 to 120, 132, 150, 181, 182, 189, 191 to 194, 209, 215, 216, 218, 221, 223 to 225.- Issues in `docs/spec/issues/`: 65. 48 applied, 16 deferred, 1 rejected.
- Seed scenarios: 10 (s01 to s10).
- Operations: 103. 97 are used by a screen. Every operation has an API test.
- Operations that no screen uses: `catalog.entities`, `deadlines.record_condition`, `documents.record`, `documents.request_verification`, `reports.receive_batch`, `underwriting.record_standards`.
- Catalog: 76 requirements of Part I are not carried by an attribute. `check_catalog.py` says that other steps cover them.

## Batch waves

The cost comes from `plans/los-poc/drafts/<wave>/record.json`. All four waves used the model `claude-opus-5-5`. In each record, every unit has the state `drafted`: 65 units in all.

| Wave | Units | Cost (USD) |
| --- | --- | --- |
| rules | 34 | 5.6594 |
| acceptance | 22 | 3.7087 |
| review | 2 | 3.4480 |
| docs | 7 | 1.5659 |
| Total | 65 | 14.3820 |

The record files do not show if a draft was used as it is or changed by a later step. The result of each step is in its own step file.

## What I could not verify

- I did not run the CI workflows on the hosted service. `check_ci.py` checks only the workflow files on disk.
- The test client does not use a real browser. I did not check the layout of a screen, the style or the keyboard use.
- I did not run the HTTP server on a network port. The web and API checks used the in-process test client and the `los api call` command.
- I checked 5 pages and 2 API calls on the clean database. The tests check the other operations and screens.
- The 32 deferred IDs and the 16 deferred issues are not built. This is by design, but the product does not carry them.
- No lawyer reviewed the specification or the institution decisions. Nothing here is legal advice.
- I did not check the batch costs against the invoice of the provider. The numbers are from the record files.
