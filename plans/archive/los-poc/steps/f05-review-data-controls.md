---
id: f05-review-data-controls
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/data-controls.findings.md
  - plans/los-poc/records/review/data-controls.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f05-review-data-controls-*.md
lane: integration
gate: python3 scripts/check_review.py data-controls && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-05T00:37:25Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Review of data-controls: check each finding, repair what is real

Area: catalog, facts, parameters, monitoring, controls, reports, retention. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f05-review-data-controls`. It copies `plans/los-poc/records/review/data-controls.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `data-controls.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `data-controls.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
- Repair each confirmed finding in the smallest way. The failing test stays as a regression test, beside the tests of the module, with its `pytest.mark.spec(...)`.
- Add findings of your own when you see them, with the next number.

## Do not change

- The specification.
- The numbers of the acceptance tests of section 11.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- Each finding has a verdict with evidence.
- Each confirmed finding has a test that failed before the repair.
- The gate passes.

## Record

- 2026-12-04. `python3 scripts/check_review.py data-controls && python3 scripts/dev.py check` passed. Review, lint and format checks passed. All 1,783 tests passed. The HTTP tests required a run outside the sandbox.
- The batch had no draft. Direct review confirmed 14 findings, rejected none and opened one specification issue. The 20 selected regression cases gave 17 failures and 3 passes on the original commit. All 20 passed after the repairs.
- G-08 blocks an obsolete register row with `G08_ROW_STALE`. Rebuild the open quarter to remove obsolete rows. A documented exclusion removes the row from open quarters.
- The open register lineage query returns all income input versions in `ValueLineage.facts`. It does not prove the source of a locked register value. See `f05-review-data-controls-report-lineage` for revision 2.
- The pre-printed waiver type is now in the catalog. The rule that refuses this type is unchanged.
- The separate context check still reports the pre-existing plan graph overlap among f05, f06 and f07. The separate catalog and issue checks still report the existing section 3.14 parser mismatches and the malformed e02 issue. The graph fields, the parser and the e02 issue were not changed.

## Resume notes

(none)
