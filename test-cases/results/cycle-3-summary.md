# System test cycle 3: summary

Date: 2026-12-08. Branch under test: the branch of step `v01-system-test` of plan role-pilot, from commit `bbcf9ea` (after step `k01-walk-findings`).
Run record: [cycle-3-run.md](./cycle-3-run.md). Plan and cases: [../README.md](../README.md). Cycle 2: [cycle-2-summary.md](./cycle-2-summary.md).

## Result

| Item | Value |
| --- | --- |
| Entry check (`python3 scripts/dev.py check`) | 3105 tests passed before the first run; 3108 tests passed after the two repairs |
| Cases | 30 (5 happy paths, 18 edge cases, 7 role cases) |
| Cases passed | 30 |
| Cases failed | 0 |
| API calls | 1120 in one run |
| Environment fix | None. The database is the one that `los load` makes. |

The cycle passes. The first run had 28 cases passed: RC-04 and RC-05 failed with one check each (SYS-D12 and SYS-D11). Both findings are repaired, and all cases ran again. No check and no expected result changed.

## New cases

| Case | What it tests | Result |
| --- | --- | --- |
| RC-01 | The representative enters an application. Only the loan officer prices and completes it. | pass |
| RC-02 | The appraiser and the appraisal order. | pass |
| RC-03 | The examiner reads and changes nothing. | pass |
| RC-04 | A scored approval, to a booked loan. | pass (after the repair of SYS-D12) |
| RC-05 | A scored denial and its notice of action. | pass (after the repair of SYS-D11) |
| RC-06 | The compliance marks. | pass |
| RC-07 | The work lists and the application number. | pass |

## Changes to the test since cycle 2

No expected result of an earlier case changed.

- HP-01 now gives the written list of settlement service providers (condition `settlement_provider_list_sent`) on the day of the Loan Estimate. A new check reads DL-03 as `met`. The record of step `b03-deadlines-final-status` says that the flow was wrong without this act.
- `flows.py`: `build_consumer_home` takes the user who does the data entry, and an act to do before the pricing. It records no population when the persona has none. The earlier cases use the same acts as before.
- `harness.py`: new users `CSR`, `EXAM` and `OFFICER2`.
- `data.py`: six new personas.

## Findings

| ID | Severity | State | Case | What the first run showed, and the repair |
| --- | --- | --- | --- | --- |
| SYS-D11 | medium | fixed | RC-05 | The notice of action (N-01) printed the name of the fictional credit bureau without "(fictional)". Institution decision P-14 says that each notice that prints the name adds it. Repair: N-01 adds the word with the same function as N-12 and N-13. The stored name does not change. Test: `tests/notices/test_n01_n03.py`. |
| SYS-D12 | low | fixed | RC-04 | After the pricing named a report, the list of credit reports gave `source` as null. Institution decision P-14 says that the report has the source `third_party`. Repair: the list does not read the source of the two use flags. Test: `tests/api/test_credit_reports.py`. |

One assertion of an earlier unit test of N-01 expected the bureau name without "(fictional)". It now expects the name with the word, as P-14 says.

## Limits that remain

These points do not fail a case.

- RC-02: the demonstration has one appraiser user. The "second user with no link" is the loan officer, the representative and the credit analyst. The case also proves that the appraiser can not complete the order of another evaluator.
- RC-03: the loop of reads does not include these operations. `monitoring.get` is refused by decision P-13, and the case proves it. `valuations.mine` and `valuations.desk_item` belong to the appraiser. `feedback.list` is for the administrator and compliance (step `h02-feedback`); the role matrix says that the examiner reads each read of a staff role, so the owner can decide this. The `hmda.` reads are not in the loop, because the preview of an open quarter reads the monitoring store (record of step `c02-operation-roles`).
- RC-03: a read with an ID that the case does not have gets a placeholder. For such a read, the case proves only that the answer is not 401, 403 or a server error.
- RC-06: the case tests three regimes. It does not test each mark of each regime.
- The limits of cycle 2 were not examined again, other than by the cases that ran.
