# CI baseline

Measured 2026-12-12. The landed checkout is commit
`33270603d53437356957e8a3c1bfac09a6f505e3`, tree
`fef3999838bcd1d8363304752dad43bdcc5368ab`. The SHA-256 of `uv.lock` is
`61f4764a81e1cccd453645d43376361a54236fa535e98ae56bf7c7d40dd3623e`.

## Existing hosted runs

The last completed pull request is [PR #13](https://github.com/dullroar/reg-driven-los-poc/pull/13).
Its [test job](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49028163249/job/150805547118)
passed on the PR merge checkout `a823bf8ef790bf89097d8c1c475af2072fa64bc1`,
which merged head `6e5dfa49eab392636e4aa213251aa334459650f6` into base
`b88ad3bd5de612fee1425f4543cf4039b6d05543`. The GitHub commit API
reports the same tree `fef3999838bcd1d8363304752dad43bdcc5368ab` for this
merge checkout and the landed commit. The workflow uses
`ubuntu-latest`; this job's log identifies Ubuntu 26.04.1 and image
`ubuntu-26.04` version `20261129.15.1`. The runner's actual CPU count and
xdist worker count were not printed. The workflow leaves `LOS_TEST_PROCESSES`
unset, so the runner uses xdist `auto`; do not assume a worker count.

The trigger-to-job completion was 607 seconds, including 3 seconds before the
job started. The job log shows setup-uv from 21:25:11.107 to the next step at
21:25:14.266 UTC and locked sync to 21:25:15.344. `dev.py check` ran from
21:25:15.344 to 21:35:03.010, about 588 seconds. Lint completed by
21:25:15.701. Catalog pytest reported 26 passed in 0.07 seconds; the remainder
reported 4,935 passed and 23 subtests passed in 585.93 seconds. There were no
reported skips or xfails. The direct checks and smokes began at 21:35:03.010;
the final smoke began at 21:35:06.796. The log does not separately report all
step end times, queue allocation, CPU use or per-node durations.

The [main push test](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49029271614/job/150809109144)
passed on the landed commit. It used the same Ubuntu image version as the PR.
The trigger was 21:36:00 UTC, the job started 21:36:02 and completed 21:45:39:
579 seconds from trigger, 2 seconds before job start and 577 seconds in the
job. At API timestamp precision, checkout took 3 seconds, uv setup 3 seconds,
locked sync 1 second, lint and tests 562 seconds, and direct checks and smokes
4 seconds. The log reports lint complete by 21:36:11.622, 26 catalog tests in
0.06 seconds, and 4,935 remaining tests and 23 subtests in 560.88 seconds.
It reports no skips or xfails. CPU and actual auto-worker counts were not logged.
The independent [context push](https://github.com/dullroar/reg-driven-los-poc/actions/runs/49029271620)
also passed.

The older hosted measurements in the archived performance baseline predate the
fixes. They locate the original bottleneck, but cannot establish the gain from
sharding the landed suite. The archived candidate used the same `src`, `tests`,
`pyproject.toml`, `uv.lock` and `scripts/dev.py` as the landed commit. Its
three local ten-worker checks had a 255.19 second median; a serial check took
894.33 seconds. These are local host measurements, not hosted comparisons.
See [archived verification](../../archive/test-gate-performance/records/verification.md).

## Inventory and timing source

A local collection on the landed checkout used the project entry point:

```sh
UV_NO_SYNC=1 python3 scripts/dev.py test -o 'addopts=--strict-markers --import-mode=importlib' --collect-only -q
```

It found 4,961 unique node IDs across 435 modules, including 26 in
`tests/test_catalog.py`. The environment was copied from the performance-plan
worktree and pointed at this checkout; sync was disabled because the sandbox
cannot write the normal uv cache. This is collection evidence, not a new locked
installation. Raw collection is in the external temporary work directory.
The largest module by count is `tests/api/test_openapi.py` with 325 nodes;
node counts alone do not establish run time.

The plan needs a fixed, versioned module weight table for reproducible shard
assignment. The local `--durations=0` run provides the input: sum setup,
call and teardown durations for each module, retain the measurement source and
rounding, and use a stable path sort for ties. The weights are estimates, not
proof of hosted performance. Use a documented fixed fallback weight for new
modules. Collection must remain authoritative: timing data must never filter
nodes. The fixture session setup can occur in different modules when scheduling
changes, and one sample cannot predict all parallel contention.

## Checks and missing measurements

`.github/workflows/test.yml` produces `test` on pull requests, pushes to main
and manual dispatch. It runs lint, catalog tests, the remaining pytest suite,
then the separate specification, catalog, parameter, rule, issue, trace, API,
documentation, job-aid and smoke checks. `.github/workflows/context.yml`
produces independent `context` results on the same triggers. The image workflow
is separate. The current merge script checks the PR head and requests a
SHA-pinned squash merge, but accepts a `none` check state. On 2026-12-12, the GitHub branch and protection endpoints reported
`protected=false`, protection disabled and no required contexts or checks; the
branch rules endpoint returned an empty list. These settings can change. Verify
them again before a merge decision.

Neither existing hosted run measures alternative worker counts or per-module
setup and call durations. The plan's representative hosted worker-count
requirement remains open. Measure alternative worker counts in the step 05
same-code hosted comparison, retaining each job's CPU, actual worker count,
per-node durations, queue and full workflow completion times. If that evidence
is not collected, the requirement is unmet. The local timing data cannot stand
in for hosted worker scaling. No standalone baseline run is required to reuse
the two existing runs.

A sandboxed four-worker timing run stalled with all workers waiting on futexes
after reporting 1% progress. It was interrupted and is not timing evidence.
A bounded API and web probe outside the sandbox passed 19 tests in 3.77 seconds.
A full four-worker duration run outside the sandbox passed in 373.41 seconds
wall, with 790.63 seconds user and 57.88 seconds system CPU. It passed 26
catalog tests, 4,935 remaining tests and 23 subtests. This WSL2 host has 20
logical CPUs and an Intel Core Ultra 7 255HX. The copied environment and warm
caches are described above. The command was:

```sh
UV_NO_SYNC=1 LOS_TEST_PROCESSES=4 PYTEST_ADDOPTS='--durations=0 --durations-min=0' python3 scripts/dev.py check
```

The external `module-weights.csv` sums pytest's two-decimal setup, call and
teardown durations by collected module, sorted by path. All 435 modules have
entries. The output includes 23 extra call entries for subtests; their times
may overlap parent calls. The sums are weights, not exact elapsed time. The
slowest summed modules were `tests/web/test_text_compliance.py` (179.94 s),
`tests/web/test_text_reports_admin.py` (150.42 s),
`tests/web/test_text_decision.py` (72.92 s) and
`tests/web/test_text_applications.py` (68.73 s). These are local estimates,
not hosted measurements. The API and web fixtures build one template per
process and copy it for each test; the archived verification measured the
web shell and API spec modules separately. The raw log, time report, collection
and module table are under the external plan work directory.
