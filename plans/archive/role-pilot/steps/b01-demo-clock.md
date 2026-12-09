---
id: b01-demo-clock
status: done
depends_on: []
touches:
  - src/los/commands/load.py
  - src/los/commands/daily.py
  - src/los/db/loader.py
  - data/seed/00-institution/settings.csv
  - tests/db/test_load_command.py
  - tests/db/test_load_clock.py
  - tests/test_cli.py
  - tests/services/test_daily.py
lane: loader
gate: python3 scripts/dev.py test tests/db tests/test_cli.py tests/services/test_daily.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T18:52:53Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Set the demonstration clock when the seed data loads, and make the daily command read it

## The findings (F-01 high, F-18 low)

Read `plans/archive/role-pilot/reference/findings.md`, rows F-01 and F-18. After `los load`, the page header shows the date of the computer, and the seed data is dated February and March 2027. The command `los daily` uses the clock of the computer and not the demonstration clock.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-6.
- `src/los/clock.py` and the function `_demo_clock` in `src/los/operations/registry.py`: the setting `demo_now` in the table `app_setting`.
- `src/los/operations/clock.py` (`clock.set`): how the setting is written today.
- `src/los/commands/load.py`, `src/los/db/loader.py`, `src/los/commands/daily.py`.

## Change

- Write the tests first: after a load of the seed, the demonstration clock is the value of the seed; after a load of a seed folder with no settings file, the clock is not set; `los daily` with no `--today` uses the demonstration clock when it is set.
- Add `data/seed/00-institution/settings.csv` with the columns `key,value` and one row: `demo_now,2027-03-03T09:00:00-06:00`.
- Make the loader write each row of that file into `app_setting`. A seed folder with no such file changes nothing: the fixture in `tests/fixtures/seed/` stays as it is.
- Add the option `--no-clock` to `los load`. With it, the loader does not write `demo_now`.
- Make `los daily` read the demonstration clock in the way that the operation `jobs.run_daily` does. The option `--today` still wins.

## Do not change

- The meaning of `clock.set`. Files outside `touches`. The `gate` command.

## Done when

- After `python3 scripts/dev.py los load --reset`, the page header shows `demonstration date: 2027-03-03`.
- The system test passes. Each case sets its own clock.
- The gate passes.

## Record

Date: 2026-12-07. F-01 and F-18 are repaired.

Command (the gate), run from the repository root:
`python3 scripts/dev.py test tests/db tests/test_cli.py tests/services/test_daily.py && python3 test-cases/run.py && python3 scripts/dev.py check`

Result: pass. 56 step tests passed. 23 of 23 system test cases passed. `check` passed with 1922 tests.

The header rule was checked in two parts, not in a browser. A test proves that the session clock is fixed at 2027-03-03 after a load. The template `base.html` shows "demonstration date" for a fixed clock.

Decisions that later steps need:

- `load_seed` writes the settings files only with `settings=True`. The default is false, because some test fixtures load `data/seed` and then insert `demo_now` themselves. A new caller that needs the demonstration clock must give `settings=True`. `los load` does.
- `los load` stamps the seed rows (`created_at` and the facts) with the demonstration moment, so that no seed row is later than the demonstration clock. With `--no-clock`, or with no settings file, it uses `default_clock()` as before. With `--no-clock`, the seed dates are still in 2027.
- When `demo_now` is set, it wins over `LOS_NOW` in `los daily`, as in `jobs.run_daily`. At load, the seed moment also wins over `LOS_NOW`.
- `docs/demo-script.md` still tells a person to set the clock by hand. This step did not change it (see F-21 and step `g06-reader-documents`).

## Resume notes

(none)
