---
id: f04-review-workflow
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/workflow.findings.md
  - plans/los-poc/records/review/workflow.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f04-review-workflow-*.md
lane: integration
gate: python3 scripts/check_review.py workflow && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-05T00:23:15Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Review of workflow: check each finding, repair what is real

Area: events, states, gates, decision, closing. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f04-review-workflow`. It copies `plans/los-poc/records/review/workflow.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `workflow.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `workflow.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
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

- 2026-12-04. The gate `python3 scripts/check_review.py workflow && python3 scripts/dev.py check` passed. The review check reported OK. Lint and format checks passed. All 1,763 tests passed.
- The batch stopped at its token limit and gave no draft. The local review recorded 15 confirmed findings, no rejected findings, and 2 specification issues. Regression checks for all confirmed findings failed before the repairs and passed after them.
- Record commitment acceptance before consummation. Gate G-05 requires records of applicable Loan Estimate and Closing Disclosure waits. Gate G-06 checks dated policies and requires different users for authorization and release, even with a compensating control. Gate G-07 rechecks all three term sets.
- The snapshot adds `fact_versions[entity][entity_id][attribute]` and `determinations[].determination_id`. The committee decision event includes `decided_by` and ranked `reasons`. The API parity check passed.
- The separate context check still reports shared lanes and overlapping paths among the existing review steps. The issue check still reports two errors in `e02-seed-agricultural-loader-rejects-expected-csv.md`. This step did not change those files, lanes, or paths.

## Resume notes

(none)
