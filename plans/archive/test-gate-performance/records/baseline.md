# Test gate baseline

Measured 2026-12-12 at commit `b88ad3bd5de612fee1425f4543cf4039b6d05543`. The SHA-256 of `uv.lock` was `61f4764a81e1cccd453645d43376361a54236fa535e98ae56bf7c7d40dd3623e`. The host was WSL2 Linux 6.6.87.2 on an Intel Core Ultra 7 255HX, 20 logical CPUs. The driver used Python 3.12.3, the worktree environment and a warm uv cache. Each run used ten workers and `UV_OFFLINE=1`. Set the work directory before running these commands.

```sh
WORK="$HOME/repo-work/reg-driven-los-poc/test-gate-performance"
UV_OFFLINE=1 LOS_TEST_PROCESSES=10 /usr/bin/time -v -o "$WORK/gate-N.time" python3 scripts/dev.py check >"$WORK/gate-N.log" 2>&1
```

| Run | Result | Wall time | User CPU | System CPU |
| --- | --- | ---: | ---: | ---: |
| 1 | 4,947 passed, 23 subtests passed | 25:26.00 | 2,892.19 s | 169.17 s |
| 2 | 4,947 passed, 23 subtests passed | 23:53.96 | 2,685.37 s | 164.99 s |
| 3 | 4,947 passed, 23 subtests passed | 24:25.70 | 2,766.39 s | 160.63 s |

The median wall time was 24:25.70. The first attempt at run 2 stopped at 73%. Its incomplete log and empty timing file are retained separately. It is not included in the results.

## Actions

On the baseline commit, the [push test job](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48992794912/job/150690978616) passed in 53m05s. Its lint and tests step took 52m46s. The uv install took 4s, locked sync 1s, and the separate checks and smokes after pytest 4s, at Actions timestamp precision. The [context job](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48992794913/job/150690978775) passed in 21s. Its pinned library install took 4s and controls 5s. These hosted times are not comparable to the local host.

Historical only: the [PR #11 test job](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48982841474/job/150659492491) took 56m31s total, including 56m13s for lint and tests and 56m11s for pytest. Its locked sync and uv install took 2s each. Direct controls before smoke took about 5s.

## Gate inventory

The active plans name five full checks: this plan's step 05 has one and step 06 has two, one normal and one serial; `ci-critical-path` step 05 and `compliance-audit-transfer` step 22 each have one. The test workflow calls the full check once per job, on PR and main-push revisions. The Bash Ralph driver runs the unchanged step gate once per verify attempt on the step worktree, then checks scope and secrets and uses `git merge --no-ff`. Its preflight is separate; merge adds no pytest run. `prit-04-merge.sh` reads CI status for the PR head and sends a SHA-pinned squash merge; it does not run pytest locally. Merge time is not measured here.

## Profile and duration evidence

The serial command below measured the suspected tail case. It passed in 310.71s; pytest assigned 310.14s to the call and less than 0.005s to setup. This is one node, not the entire module or a full-gate time.

```sh
UV_OFFLINE=1 python3 scripts/dev.py test 'tests/web/test_text_compliance.py::test_a_final_application[book_a_home_loan]' --durations=0 --durations-min=0.001
```

The same node passed under the following profile in 833.87s wall time, with 816.10s user and 16.72s system CPU. The profile changes execution time and the cumulative values overlap; do not add them or treat them as uninstrumented timings.

```sh
UV_OFFLINE=1 python3 scripts/dev.py run -- python -m cProfile -o "$WORK/web.prof" -m pytest 'tests/web/test_text_compliance.py::test_a_final_application[book_a_home_loan]'
```

In this profile, 207 `spec_trace_item` calls took 466.132s cumulative. The web `_spec_html` function took 257.669s across 294 calls. Across the whole node, `registry._load_modules` took 249.834s in 362,331 calls: 362,002 from `call_operation` and 329 from `all_operations`. These aggregates overlap, and this profile does not assign all registry calls to `_spec_html`. `load_catalog` ran 1,944 times and took 15.573s cumulative. The latter is repeated initialization, but it is smaller than the trace and render paths in this profile.

`tests/db/test_loader.py` passed all 19 tests in 2.66s; its largest setup entries rounded to 0.01s. It is not a slow setup-heavy representative. A web fixture module is measured separately. The first collection command produced per-module counts because the project already adds `-q`; a second collection retains strict markers and import mode while overriding the extra quiet option to obtain node IDs.

For setup, two independent serial runs of `tests/web/test_shell.py` passed 10 tests in 5.34s and 5.56s pytest time. The processes started cold, but the uv and filesystem caches were warm; neither is a cold-machine measurement. Each test's setup was 0.43–0.64s, versus 0.04–0.11s per call. Under cProfile, ten `db_path` fixtures took 4.711s cumulative, including ten `init_db` calls at 4.355s. There were 200 SQLite `executescript` calls at 2.383s; these are inclusive profile measurements and do not prove a specific storage mechanism. The fixture builds a separate file database for each test. Reproduce with:

```sh
UV_OFFLINE=1 python3 scripts/dev.py test tests/web/test_shell.py --durations=0 --durations-min=0.001
UV_OFFLINE=1 python3 scripts/dev.py run -- python -m cProfile -o "$WORK/shell.prof" -m pytest tests/web/test_shell.py
```

Node collection with the original strict markers and import mode retained found 4,947 nodes. Raw node IDs and profiles are in the external plan work directory.

A temporary timing wrapper measured the same web node inside the actual TestClient portal threads. The test passed in 292.01s pytest time, 292.44s wall, with 279.19s user and 12.16s system CPU. It measured 207 `Trace.__init__` calls at 168.653s inclusive, including 414 `markers` calls at 165.684s. It measured 294 `_spec_html` calls at 70.964s inclusive, 362,331 `_load_modules` calls across the node at 62.121s, and 1,942 runtime catalog loads at 7.892s. These are instrumented wall-time sums; nested calls overlap, and the wrappers add overhead. The raw probe and JSON results are in the external work directory. To repeat with that saved probe:

```sh
UV_OFFLINE=1 PYTHONPATH="$WORK" LOS_PROBE_OUTPUT="$WORK/web-probe-repeat.json" python3 scripts/dev.py test -p los_timing_probe 'tests/web/test_text_compliance.py::test_a_final_application[book_a_home_loan]'
```

## Ranked findings and scope

1. In the measured long web case, trace construction repeatedly scans source and test markers. Its 168.653s inclusive probe total is the largest measured component. The operation is in `src/los/operations/spec.py`; the scan is in `scripts/trace.py`.
2. Specification HTML rendering and repeated operation module loading are also material in that case. Their timings overlap, so they cannot be added. See `src/los/web/routes/spec.py` and `src/los/operations/registry.py`.
3. The web shell fixture repeatedly builds a file database. Schema initialization dominated that representative module's setup profile. Test isolation and the real initialization tests must remain intact.
4. Catalog loading repeats in the long case but was smaller in the probe. The result does not establish the total cost of catalog loading across the complete suite.

The first two findings are outside step 02's listed initialization paths. That step requires a plan scope update before changing an out-of-scope bottleneck. Step 03 covers fixture reuse, subject to its isolation tests. These measurements do not establish a complete attribution of the full-gate median to individual causes.

## Direct controls

On the same host after the timed test workloads, separate serial commands passed: `python3 scripts/trace.py coverage --strict` in 0.78s, `python3 scripts/trace.py reqs --strict` in 0.79s, `python3 scripts/check_api_parity.py --docs` in 0.28s, and `python3 scripts/check_context.py` in 4.04s. These are warm local elapsed times; they are not pytest time and are not included in the full-gate timings. Full-gate times include driver, lint, environment checks and pytest. Run 1 reported 1,525.38s pytest versus 1,526.00s total; run 2 reported 1,433.59s versus 1,433.96s; run 3 reported 1,465.14s versus 1,465.70s. The measured difference includes lint and driver/environment overhead; it does not isolate each part.
