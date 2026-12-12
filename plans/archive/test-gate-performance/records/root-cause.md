# Trace and registry repeat work

The trace operations retain one trace snapshot. The key contains the sorted paths, identity and content hashes of the specification, deferred list, trace script, Python source and test files, and reference CSV files. A lock serializes builds. The operation checks the key before and after a build and retries a changed input. Three failed attempts raise an error. Results returned to callers are new values. Detail text is read from the current specification. Direct trace commands do not use the cache.

The registry scans operation modules once after a successful scan. Later registrations still update the live registry. A failed scan is retried. A missing operation still returns 404.

## Measurements

The baseline is in [baseline.md](./baseline.md). The candidate is based on commit `e0160ea` with the step 02 changes. The same host, worktree environment, warm uv cache and `UV_OFFLINE=1` were used. The runs were serial. They are single runs, not a full-gate estimate. `$WORK` is the external plan work directory.

The same unprofiled booked-loan node passed in 63.13 s pytest time and 63.53 s wall time. The baseline passed in 310.71 s pytest time. Candidate user and system CPU were 57.33 s and 5.20 s. The raw candidate files are `$WORK/root-cause-matched.log` and `$WORK/root-cause-matched.time`.

The same timing probe passed in 64.66 s pytest time and 65.11 s wall time. The baseline probe passed in 292.01 s pytest time and 292.44 s wall time. The probe sums are inclusive and overlap. The probe adds overhead. The candidate probe is a copy of the original with two added discovery counters; the original probe and baseline output remain unchanged.

| Probe item | Baseline calls | Baseline inclusive time | Candidate calls | Candidate inclusive time |
| --- | ---: | ---: | ---: | ---: |
| `Trace.__init__` | 207 | 168.653 s | 1 | 0.789 s |
| `markers` | 414 | 165.684 s | 2 | 0.775 s |
| `registry._load_modules` | 362,331 | 62.121 s | 362,331 | 0.075 s |
| `web._spec_html` | 294 | 70.964 s | 294 | 16.284 s |
| `runtime.load_catalog` | 1,942 | 7.892 s | 1,942 | 7.745 s |

The baseline `_load_modules` ran a package scan on each call. The candidate's added `registry._scan_modules` counter recorded one scan, at 0.034 s inclusive. The global `pkgutil.iter_modules` wrapper saw 106 calls from all code; it does not count only this registry. Raw candidate files are `$WORK/root-cause-probe.log`, `$WORK/root-cause-probe.time`, `$WORK/root-cause-probe.json`, and `$WORK/los_timing_probe_discovery.py`.

The original cProfile node passed in 120.45 s wall time, with 113.88 s user and 5.66 s system CPU. The baseline took 833.87 s wall time. Profile overhead changes elapsed time. Cumulative times overlap and do not add to a total.

| Profile item | Baseline calls | Baseline cumulative | Candidate calls | Candidate cumulative |
| --- | ---: | ---: | ---: | ---: |
| `spec_trace_item` | 207 | 466.132 s | 207 | 9.422 s |
| `registry._load_modules` | 362,331 | 249.834 s | 362,331 | 0.091 s |
| `web._spec_html` | 294 | 257.669 s | 294 | 34.972 s |
| `load_catalog` | 1,944 | 15.573 s | 1,944 | 15.181 s |

The candidate profile records one `registry._scan_modules` call at 0.058 s cumulative. Raw candidate files are `$WORK/root-cause-web.prof`, `$WORK/root-cause-profile.log` and `$WORK/root-cause-profile.time`.

## Step gate

On 2026-12-12, the amended step gate passed with `UV_OFFLINE=1`:

```sh
python3 scripts/dev.py test tests/test_catalog.py tests/test_params.py tests/test_runtime.py tests/db && test -s plans/test-gate-performance/records/root-cause.md && python3 scripts/dev.py test tests/api/test_spec_ops.py tests/operations/test_registry.py tests/web/test_spec_pages.py tests/web/test_healthz.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict
```

The first test command passed 93 tests in 8.65 s. The second passed 43 tests in 13.65 s. Strict coverage reported 218 done of 218. Strict requirements reported 213 done and 27 deferred of 240. The raw output is `$WORK/root-cause-gate.log`.

The cache hashes matching file contents on each access. This costs file reads but detects same-size edits even when file timestamps match. It retains one snapshot per process. It does not share mutable results or a live runtime. The registry retains the successful scan for the process lifetime; dynamically registered operations remain available. A new operation module added on disk after that scan needs a new process.
