---
gist: "Read me when: you need to shorten LOS test gates and keep the evidence for every requirement."
---

# Shorter test gates with the same coverage

Measure one complete check first. Reduce work that every test repeats. Then move equivalent assertions to one common gate that runs before the checks that use it. Keep the full gate for release and merge. See [goal.md](./goal.md) for acceptance.

## Starting evidence

- The [parallel-test change](../archive/demo-correctness/steps/o00-setup.md) measured 3,172 tests at 16m53s serial and 3m57s in one ten-process comparison. The recorded full checks on that configuration took 4m40s and 5m38s. Use a new baseline on the current checkout.
- The [final demo retest](../archive/demo-correctness/records/final-checks.md) reports 4,947 tests and 23 subtests in 16m49s. Use this count to check that the new baseline covers the expected suite. Compare times only when the checkout and run settings are recorded.
- The [PR #11 Actions job](https://github.com/dullroar/reg-driven-los-poc/actions/runs/48982841474/job/150659492491) passed the same counts in 56m11s of pytest time. Profile locally to find repeated work and measure hosted CI separately under the [CI plan](../ci-critical-path/plan.md).
- `scripts/dev.py check` lints and runs pytest with xdist. `LOS_TEST_PROCESSES` defaults to `auto`. The [test workflow](../../.github/workflows/test.yml) calls this entry point. The archived [retest gate](../archive/demo-correctness/steps/v01-retest.md) also runs the system cases and several independent controls. Time them separately.
- `tests/conftest.py` loads the catalog once per worker for its fixture. Its `conn` and `rt` fixtures still build a fresh schema and load reference and parameter data. `tests/api/conftest.py` and `tests/web/conftest.py` each build a seeded file database per test. `src/los/db/loader.py:load_reference` loads the catalog again. `src/los/runtime.py:open_runtime` loads it on open. These are profiling leads.
- A 2026-12-12 profiling note from `compliance_poc` reported repeat YAML parsing, schema checks and source hashing in `compliance_common/pack.py:load_pack`. The fix cached validated input by content and had a call-count guard. Use the same method here. Profile the LOS entry point and fix its measured cause.

## Steps

| Step | Goal | Depends on |
| --- | --- | --- |
| [01-profile](./steps/01-profile.md) | Measure the full gate and profile the slowest modules. | None |
| [02-root-cause](./steps/02-root-cause.md) | Remove measured repeat work in initialization. | 01 |
| [03-fixtures](./steps/03-fixtures.md) | Reuse proven setup with an isolated database for each test. | 02 |
| [04-map-assertions](./steps/04-map-assertions.md) | Map duplicate assertions to common checks and consumers. | 03 |
| [05-common-gate](./steps/05-common-gate.md) | Run shared tests once, first, on each full-gate checkout. | 04 |
| [06-verify](./steps/06-verify.md) | Prove coverage, fail-closed behavior and measured savings. | 05 |

Run these steps in order. Their measurements and test inventories depend on the previous checkout state.
