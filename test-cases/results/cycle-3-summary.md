# System test cycle 3: summary

Date: 2026-12-08. Branch under test: the branch of step `v01-system-test` of plan role-pilot, from commit `bbcf9ea` (after step `k01-walk-findings`).
Run record: [cycle-3-run.md](./cycle-3-run.md). Plan and cases: [../README.md](../README.md). Cycle 2: [cycle-2-summary.md](./cycle-2-summary.md).

## Result

| Item | Value |
| --- | --- |
| Entry check (`python3 scripts/dev.py check`) | 3105 tests passed |
| Cases | 30 (5 happy paths, 18 edge cases, 7 role cases) |
| Cases passed | 28 |
| Cases failed | 2 (RC-04, RC-05), one check each |
| API calls | 1120 in one run |
| Environment fix | None. The database is the one that `los load` makes. |

The cycle is complete: each case ran, and each failed check has a finding. The cycle does not pass, because two findings are open.

## New cases

| Case | What it tests | Result |
| --- | --- | --- |
| RC-01 | The representative enters an application. Only the loan officer prices and completes it. | pass |
| RC-02 | The appraiser and the appraisal order. | pass |
| RC-03 | The examiner reads and changes nothing. | pass |
| RC-04 | A scored approval, to a booked loan. | fail (SYS-D12) |
| RC-05 | A scored denial and its notice of action. | fail (SYS-D11) |
| RC-06 | The compliance marks. | pass |
| RC-07 | The work lists and the application number. | pass |

## Changes to the test since cycle 2

No expected result of an earlier case changed.

- HP-01 now gives the written list of settlement service providers (condition `settlement_provider_list_sent`) on the day of the Loan Estimate. A new check reads DL-03 as `met`. The record of step `b03-deadlines-final-status` says that the flow was wrong without this act.
- `flows.py`: `build_consumer_home` takes the user who does the data entry, and an act to do before the pricing. It records no population when the persona has none. The earlier cases use the same acts as before.
- `harness.py`: new users `CSR`, `EXAM` and `OFFICER2`.
- `data.py`: six new personas.

## Findings

| ID | Severity | State | Case | What the run shows |
| --- | --- | --- | --- | --- |
| SYS-D11 | medium | open | RC-05 | The notice of action (N-01) prints the name of the fictional credit bureau without "(fictional)". Institution decision P-14 says that each notice that prints the name adds it. The score, the range, the key factors, the address and the telephone number are in the notice. The probable cause is in `src/los/notices/render.py`: the data of the AR-17 part takes `cra_name` as stored. N-12 and N-13 add the word in `src/los/notices/content.py`. |
| SYS-D12 | low | open | RC-04 | `GET /parties/{party_id}/credit-reports` gives `source` as `third_party` right after the pull. After the pricing names the report, it gives `source` as null. Institution decision P-14 says that the report has the source `third_party`. The probable cause is in `src/los/operations/credit_reports.py`: it gives a source only when all facts of the report have the same source, and the use flag has another one. |

To test again after a repair: `python3 test-cases/run.py --only RC-04 RC-05`, then all cases.

## Limits that remain

These points do not fail a case.

- RC-02: the demonstration has one appraiser user. The "second user with no link" is the loan officer, the representative and the credit analyst. The case also proves that the appraiser can not complete the order of another evaluator.
- RC-03: the loop of reads does not include these operations. `monitoring.get` is refused by decision P-13, and the case proves it. `valuations.mine` and `valuations.desk_item` belong to the appraiser. `feedback.list` is for the administrator and compliance (step `h02-feedback`); the role matrix says that the examiner reads each read of a staff role, so the owner can decide this. The `hmda.` reads are not in the loop, because the preview of an open quarter reads the monitoring store (record of step `c02-operation-roles`).
- RC-03: a read with an ID that the case does not have gets a placeholder. For such a read, the case proves only that the answer is not 401, 403 or a server error.
- RC-06: the case tests three regimes. It does not test each mark of each regime.
- The limits of cycle 2 were not examined again, other than by the cases that ran.
