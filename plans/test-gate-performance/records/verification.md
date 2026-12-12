# Final verification

## Final candidate

The corrected candidate at `08090967a050e39722ff04af2273f85ec8f8653a` passed the step gate on 2026-12-12. The gate clauses ran in order with separately captured exit codes. Each returned 0. The raw output, timing, exit statuses and exact collection lists are in the external plan work directory under `verification/corrected/`.

The first candidate at `66b9191fa3cf5cd608d075add8f3578329c7a59c` passed the full gate but failed the isolated run of the 14 added IDs. The registry test counted two process-wide `pkgutil.iter_modules` calls where it expected one. The correction counts the registry's actual `_scan_modules` calls. The isolated 14-ID run and the full gate then passed on the corrected candidate. The initial failure and measurements remain under `verification/`.

## Final measurements

The host, ten workers, warm uv cache, `UV_OFFLINE=1` and lock hash match [the baseline](./baseline.md). Each command ran alone:

```sh
UV_OFFLINE=1 LOS_TEST_PROCESSES=10 /usr/bin/time -v python3 scripts/dev.py check
```

| Run | Wall | User CPU | System CPU | Exit |
| --- | ---: | ---: | ---: | ---: |
| 1 | 255.19 s | 818.34 s | 58.83 s | 0 |
| 2 | 256.62 s | 816.24 s | 59.55 s | 0 |
| 3 | 253.46 s | 821.27 s | 59.39 s | 0 |

Each passed 26 catalog tests, 4,935 remaining tests and 23 subtests. The median was 255.19 s, compared with 1,465.70 s at baseline: 1,210.51 s less, or 82.59% faster. A hosted baseline job exists, but there is no comparable hosted candidate run.

The third run was the first clause of the exact step gate. The next clause, `LOS_TEST_PROCESSES=1 python3 scripts/dev.py check`, passed the same counts in 894.33 s wall, 714.20 s user and 48.69 s system. Then `python3 scripts/trace.py coverage --strict`, `python3 scripts/trace.py reqs --strict`, `python3 scripts/check_api_parity.py --docs`, `python3 test-cases/run.py`, `python3 scripts/check_context.py` and `test -s plans/test-gate-performance/records/verification.md` passed in that order. Coverage was 218 of 218; requirements were 213 done and 27 deferred of 240. The system test passed 68 of 68 cases with 3,326 API calls. Each clause has its own `.log`, `.time` and `.exit` file.

For comparison, the three initial-candidate checks took 253.43, 262.53 and 176.43 s wall, all exit 0. They are not the final median. The initial serial check took 900.89 s and passed; the direct gate clauses passed as well.

## Collection and added tests

Full collection contained 4,961 unique IDs. All 4,947 baseline IDs were present, and 14 were added. The 26 catalog IDs and 4,935 remaining IDs had no intersection; their union exactly matched the full collection. No assertion or marker was retired; the retained markers and independent layer checks are in [assertion-map.md](./assertion-map.md). The collection commands used `python3 scripts/dev.py test -o 'addopts=--strict-markers --import-mode=importlib' --collect-only -q`, with no target, `tests/test_catalog.py`, and `--ignore=tests/test_catalog.py` respectively.

The 14 additions cover distinct contracts or variants:

- Four trace cache tests cover input changes and result isolation, retry on change, rejection of continually changing input, and concurrent publication. They use synthetic inputs and monkeypatches to control the cache boundary; a seeded database is not relevant.
- One registry test covers one discovery scan, live registration and missing operations. It uses `seeded_rt`.
- Two template isolation variants cover API and web separately. Each deliberately creates two independent real templates and copies to prove mutations cannot leak. Reusing the fixture under test would defeat that check.
- Seven runner variants cover default, ten-worker and serial arguments; lint failure; failed and empty catalog exits; and direct test argument forwarding. They use mocked process calls and do not need a database.

One serial run of precisely the 14 added IDs on the corrected candidate passed in 3.11 s wall, 0.63 s user and 0.19 s system. The API and web template isolation calls took 1.52 s and 1.01 s. See `verification/new-nodeids.txt` and `verification/corrected/comparison.log` and `new-tests.*` in the external work directory. The initial failed run remains in `verification/new-tests.*`.

## Representative work

These serial measurements are pre-correction and use the same commands and warm cache as the baseline samples. Times are individual runs, not full-gate attribution.

| Sample | Result | Candidate pytest time | Comparison |
| --- | --- | ---: | --- |
| Web shell | 10 passed | 1.49 s | Baseline 5.34 and 5.56 s; step 03 before 6.12 s. First setup was 0.70 s and included the template; later setup was 0.01–0.07 s. |
| API spec operations | 9 passed | 2.01 s | Step 03 before 3.80 s. First setup 0.58 s; later database setups 0.02–0.05 s. Trace-list call 0.89 s. |
| Booked-loan web node | 1 passed | 67.91 s | Baseline 310.71 s; call 67.87 s. It remains a material individual hotspot. |

Commands used `python3 scripts/dev.py test` with `tests/web/test_shell.py`, `tests/api/test_spec_ops.py`, or `tests/web/test_text_compliance.py::test_a_final_application[book_a_home_loan]`, followed by `--durations=0 --durations-min=0.001`. The baseline and root-cause records explain the earlier profiles; the measurements here do not establish a complete attribution of full-gate time.

## Fail-closed demonstrations

A disposable copy of the corrected candidate was used. The original checkout and reference files were not changed. With the required `party_relationship` parent list changed to `from_party_id`, `UV_OFFLINE=1 LOS_TEST_PROCESSES=10 python3 scripts/dev.py check` exited 1 in the catalog stage. Changing it again to `to_party_id` produced a different assertion failure and exit 1 on the next invocation. Neither log shows the remainder starting. Restoring the reference made `python3 scripts/dev.py test tests/test_catalog.py` pass all 26 tests. Replacing the disposable catalog module with an empty module made the actual `check` exit 5 after reporting no tests, with no remainder. Restoring the module made all 26 catalog tests pass again. The respective logs, time files and exit files are `verification/corrected/fault-{first,changed,restored,empty,empty-restored}.*` in the external work directory.
