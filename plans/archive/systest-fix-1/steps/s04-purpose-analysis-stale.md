---
id: s04-purpose-analysis-stale
status: done
depends_on: []
touches:
  - src/los/rules/ar01_primary_purpose.py
  - tests/rules/test_ar01.py
  - tests/acceptance/test_at_20.py
  - docs/spec/issues/systest-s04-purpose-analysis-stale.md
lane: rules
gate: python3 scripts/dev.py test tests/rules/test_ar01.py tests/acceptance/test_at_20.py && python3 scripts/check_issues.py && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:24:38Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Stop a purpose analysis from deciding AR-01 after the purpose allocations change

## The finding (SYS-D04, high)

Case EC-15: a loan has 70,000 for machinery (agricultural) and 50,000 for family living. AR-01 needs a documented primary purpose analysis (OI-07). The officer records one: agricultural. Then the allocations change to 30,000 machinery and 90,000 family living. AR-01 still returns `agricultural`, from the old analysis, and AR-03 still says Regulation Z does not apply. AT-20 says that when consumer use becomes primary, AR-03 re-evaluates to covered. No task asks for a new analysis.

## Read first

- Specification section 5, AR-01, and section 11, AT-20. `docs/institution/decisions.md`, OI-07.
- `src/los/rules/ar01_primary_purpose.py`.
- `tests/acceptance/test_at_20.py`.

## Change

- Write tests first: (1) an analysis recorded before the latest change to any purpose allocation of the credit request (amount, purpose class, use) does not decide AR-01; (2) the result is then `indeterminate` with `primary_purpose_analysis` in the missing facts, so the engine opens a task; (3) a new analysis recorded after the change decides AR-01 again; (4) a single-purpose credit request still needs no analysis.
- In AR-01, compare the time of the analysis fact with the times of the purpose allocation facts that the rule reads. Use what the rule context gives about fact times; if it gives nothing, add the smallest reader to the context in `ar01_primary_purpose.py` only, or write the need under "Resume notes".
- Extend `tests/acceptance/test_at_20.py` with the case of an analysis on file.
- The specification does not say when an analysis goes stale. Write `docs/spec/issues/systest-s04-purpose-analysis-stale.md` (kind `gap`, status `deferred`, with a `## Resolution`).

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- The sequence of case EC-15 gives `indeterminate` after the edit, then `consumer` and `covered` after a new analysis.
- The gate passes.

## Record

2026-12-07. Gate: `python3 scripts/dev.py test tests/rules/test_ar01.py tests/acceptance/test_at_20.py && python3 scripts/check_issues.py && python3 scripts/dev.py check`. Result: pass (24 tests of the step; 66 issue files with 0 problems; 1814 tests in all). The new tests failed before the fix.

Decisions:

- An analysis decides AR-01 only when its fact version is newer than each `amount`, `purpose_class` and `use_of_proceeds` fact of the allocation rows. The rule compares fact version numbers, not clock times, so two records at the same time keep their order. The reader is in `ar01_primary_purpose.py`.
- One purpose class with all the proceeds still needs no analysis. Exception: an old `consumer` analysis and an exempt class give `indeterminate`.
- The analyst must change the text to record the same conclusion again, because an equal value makes no new fact version.
- Issue `systest-s04-purpose-analysis-stale` (kind `gap`, status `deferred`) has these readings.

Open points for the owner:

- The AR-01 rule version stays `"1"`, although the logic changed. `tests/rules/test_determinations.py` expects `"1"`, and that file is not in `touches`. To raise the version, change that test at the same time.
- A new allocation row does not start a run of the rules by itself (this was so before this step). The old analysis is found stale at the next run.

## Resume notes

(none)
