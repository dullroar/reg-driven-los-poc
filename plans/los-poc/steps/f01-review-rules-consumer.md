---
id: f01-review-rules-consumer
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/rules-consumer.findings.md
  - plans/los-poc/records/review/rules-consumer.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f01-review-rules-consumer-*.md
lane: integration
gate: python3 scripts/check_review.py rules-consumer && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-04T23:42:39Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Review of rules-consumer: check each finding, repair what is real

Area: AR-01 to AR-09, AR-17, AR-18 and the calculations. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f01-review-rules-consumer`. It copies `plans/los-poc/records/review/rules-consumer.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `rules-consumer.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `rules-consumer.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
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

- 2026-12-04. Gate passed. `python3 scripts/check_review.py rules-consumer && python3 scripts/dev.py check`. The review check returned `ok`. Lint and format checks passed. All 1713 tests passed. The test check used the locked dependencies and the existing cache in offline mode.
- The batch produced no draft (`max_tokens`). The direct review found 8 confirmed findings, 0 rejected findings and 3 specification issues. The 13 new regression cases failed before the repairs. All 81 focused tests passed after the repairs.
- AR-01 requires a conclusion, reasons and analyst ID for mixed allocations. AR-03 and AR-06 keep their existing outcomes. The APOR lookup compares terms in months. The spread keeps its precision. Cost allocation keeps cents exact without assigning a negative share of a positive cost.
- The three open issues cover shared EIR costs, report use by decision and pricing version, and the DL-30 timing and closing gate.
- The separate context check reports existing `plans.graph.shared-lane` and `plans.graph.touch-overlap` errors for the review steps. The separate issue check reports two existing errors in `e02-seed-agricultural-loader-rejects-expected-csv.md`. The three new issue files passed their own validation. This step did not change those existing files or checks.

## Resume notes

(none)
