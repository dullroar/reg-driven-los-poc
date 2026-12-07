# System test cycle 2: summary

Date: 2026-12-07. Branch under test: the branch of step `v01-system-retest` of plan [systest-fix-1](../../plans/archive/systest-fix-1/plan.md), from commit `8c146bc` (after steps s01 to s10).
Run record: [cycle-2-run.md](./cycle-2-run.md). Plan and cases: [../README.md](../README.md). Cycle 1: [2026-12-07-summary.md](./2026-12-07-summary.md).

## Result

| Item | Value |
| --- | --- |
| Entry check (`python3 scripts/dev.py check`) | 1913 tests passed |
| Cases | 23 (5 happy paths, 18 edge cases) |
| Cases passed | 23 |
| Cases failed | 0 |
| Checks | 811; 0 failed |
| API calls | 708 in one run |
| Environment fix | None. ENV-1 is removed. The database is the one that `los load` makes. |

## Changes to the test since cycle 1

No expected result changed. These changes are in the way that the test does its steps:

- The runner no longer writes to the database. ENV-1 and the option `--no-env-fix` are removed.
- The denial in HP-04 and EC-06 has no workaround. A refused denial now stops the case.
- HP-02 records each ownership with `POST /parties/{party_id}/relationships`, with `material_influence` set to `Y`. A new check reads AR-14 and finds both owners in `qualifying_party_ids`.
- EC-11 counts the administrators that the seed gives.

## Findings

| ID | Severity | State | Fixed by | Case | What the run shows |
| --- | --- | --- | --- | --- | --- |
| SYS-D01 | high | fixed | `s01-flood-escrow` | EC-13 | N-07 goes out and DL-29 is met. The case does not take the flood loan to booking. |
| SYS-D02 | high | fixed | `s02-flood-coverage` | EC-13 | With a 150,000 policy, G-05 has the blocker `G05_FLOOD_COVERAGE_SHORT`. With the 250,000 policy, the blocker is gone. |
| SYS-D03 | high | fixed | `s03-notice-address-and-admin` | HP-04, EC-06, EC-11 | N-01 goes out with no environment fix. The seed has a second administrator. |
| SYS-D04 | high | fixed | `s04-purpose-analysis-stale` | EC-15 | After the edit, AR-01 and AR-03 are `indeterminate`. A new analysis gives `consumer` and `covered`. |
| SYS-D05 | medium | fixed | `s05-denial-without-exception` | HP-04, EC-06 | The denial is recorded with no exception. |
| SYS-D06 | medium | fixed | `s06-party-relationship-operation` | HP-02 | The officer records both ownerships, and AR-14 reads the owners. |
| SYS-D07 | medium | fixed | `s07-notice-incompleteness` | EC-16 | N-02 goes out and lists the missing items. The daily job sets the status `closed_incomplete`. |
| SYS-D08 | low | fixed | `s08-notice-applicability` | HP-02 | The Loan Estimate for the exempt loan is refused. |
| SYS-D09 | low | fixed | `s09-birth-date-future` | EC-09 | A date of birth in the future is refused, and no party is stored. |
| SYS-D10 | low | fixed | `s10-docs-and-questions` | (documentation) | No case tests documents. The record of step s10 says that both documents are correct now. |

## Limits that remain

These points do not fail a case. The owner can read them at step `v02-audit`.

- EC-15: no task asks for a new purpose analysis. Cycle 1 named this in SYS-D04. The run shows an empty task list.
- The institution address is effective from 2025-01-01, not from the date in the step text. See the record of `s03-notice-address-and-admin`.
- N-02 gives a number of days to respond. It does not print a calendar date. See the record of `s07-notice-incompleteness`.
- The AR-01 rule version did not change, although its logic changed. See the record of `s04-purpose-analysis-stale`.
- The text of CD-1 in specification section 3.11 does not say that it applies only to an offer of credit. Step `s05-denial-without-exception` wrote no issue file for this.
- HP-05: the lock of the 2027Q1 register is still refused, because the seed application `s09-app-1` has no AR-08 determination. This is question O3.

## Issue files that the steps wrote

Each file is in `docs/spec/issues/` and has the status `deferred`. The owner decides it.

| File | Step | Subject |
| --- | --- | --- |
| `systest-s01-flood-escrow.md` | s01 | The escrow result of AR-16. |
| `systest-s02-flood-coverage.md` | s02 | The comparison of flood coverage at the gates. |
| `systest-s04-purpose-analysis-stale.md` | s04 | When a purpose analysis is stale. |
| `systest-o1-hpml-status-hidden.md` | s10 | Question O1: AR-05 hides a known HPML status. |
| `systest-o2-joint-intent-timing.md` | s10 | Question O2: the time of the joint intent check. |
| `systest-o3-hmda-lock-pending-application.md` | s10 | Question O3: a pending application and the HMDA lock. |
| `systest-o4-consumer-repayment-source.md` | s10 | Question O4: the repayment source of a consumer loan. |
