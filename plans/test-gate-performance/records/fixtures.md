# Fixture setup

Measured on 2026-12-12. The before revision was `788c2f7`, after step 02. The after runs used the fixture changes in this step. Both used the same host, worktree environment, warm cache, `UV_OFFLINE=1`, and separate serial processes. Times are single runs and include pytest overhead. `$WORK` is the external plan work directory.

```sh
UV_OFFLINE=1 python3 scripts/dev.py test tests/web/test_shell.py --durations=0 --durations-min=0.001
UV_OFFLINE=1 python3 scripts/dev.py test tests/api/test_spec_ops.py --durations=0 --durations-min=0.001
```

| Sample | Tests | Before | After | Setup phases before | Setup phases after |
| --- | ---: | ---: | ---: | --- | --- |
| Web shell | 10 | 6.12 s | 1.55 s | 10 at 0.47–0.62 s | First 0.76 s; 9 at 0.01–0.06 s |
| API spec operations | 9 | 3.80 s | 1.65 s | 5 database setups at 0.48–0.65 s | First 0.52 s; 4 at 0.02–0.03 s |

The first setup includes construction of the session template and its first copy. The API sample has four tests without the database fixture. Logs are `$WORK/fixtures-web-before.log`, `$WORK/fixtures-web-after.log`, `$WORK/fixtures-api-before.log` and `$WORK/fixtures-api-after.log`.

API and web each build their own seeded file database once per test process. Each test gets an independent SQLite backup in its own temporary directory. Both paths retain the real catalog, schema, reference files, parameters, seed and fixed clock setting. API still imports all operations before initialization. The web path keeps its existing imports. `connect` sets the same connection options for the source and copy. Root `conn`, `rt`, `seeded_rt`, and custom database fixtures still use their real loaders. This retains the schema-only and reference-loaded modes, and the identity of `conn` and `rt.conn`.

The runtime isolation test builds two independent templates for each client fixture. It mutates one copy, then checks both templates and two later copies. It also checks seed data, clock setting and foreign-key connection setup. A session fixture is local to each pytest process; `tmp_path_factory` gives each xdist worker a separate template directory. Thus no template or test copy is shared between workers. The following two-worker run passed 7 tests in 2.69 s; its log is `$WORK/fixtures-isolation-xdist.log`.

```sh
UV_OFFLINE=1 python3 scripts/dev.py test tests/test_runtime.py -n 2 -v
```

The step gate is:

```sh
python3 scripts/dev.py test tests/test_runtime.py tests/api tests/web && test -s plans/test-gate-performance/records/fixtures.md
```

The serial gate ran with `UV_OFFLINE=1` on 2026-12-12. The pytest log ended with `1790 passed in 653.96s (0:10:53)`. The evidence file was also checked separately with `test -s` and was nonempty. The detached wrapper did not write its exit file. A short detached reproduction also omitted its exit file, while the same launcher syntax in the foreground wrote exit code 0. The cause is unknown. Thus the compound command's exit status was not captured. The pytest log is `$WORK/fixtures-gate.log`.

After the gate, an external pytest hook recorded the real fixture results. Each client sample used two workers. Each worker built one template at a distinct path. The web sample made 10 distinct per-test copies, five per worker. The API sample made five distinct copies, three and two per worker. The other four API tests did not request the database fixture. The web run passed 10 tests in 1.88 s. The API run passed 9 tests in 2.47 s. Raw paths are in `$WORK/fixture-probe-web/` and `$WORK/fixture-probe-api/`; logs and the hook are in `$WORK`.

```sh
UV_OFFLINE=1 PYTHONPATH="$WORK" LOS_FIXTURE_PROBE_DIR="$WORK/fixture-probe-web" python3 scripts/dev.py test -p los_fixture_probe -n 2 tests/web/test_shell.py
UV_OFFLINE=1 PYTHONPATH="$WORK" LOS_FIXTURE_PROBE_DIR="$WORK/fixture-probe-api" python3 scripts/dev.py test -p los_fixture_probe -n 2 tests/api/test_spec_ops.py
```
