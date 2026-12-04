---
id: f02-review-rules-fca
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/rules-fca.findings.md
  - plans/los-poc/records/review/rules-fca.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f02-review-rules-fca-*.md
lane: integration
gate: python3 scripts/check_review.py rules-fca && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-04T23:54:57Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Review of rules-fca: check each finding, repair what is real

Area: AR-10 to AR-16, AR-19. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f02-review-rules-fca`. It copies `plans/los-poc/records/review/rules-fca.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `rules-fca.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `rules-fca.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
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

- 2026-12-04. Gate passed. `python3 scripts/check_review.py rules-fca && python3 scripts/dev.py check`. The review check returned `ok`. Lint and format checks passed. All 1732 tests passed.
- The batch supplied 17 findings. The review added one. Verdicts: 13 confirmed, 1 rejected, and 4 specification issues. Each confirmed finding had a failing regression before the repair. All 675 focused tests passed after the repairs.
- AR-15 needs an explicit exposure amount, including zero if the borrower has no exposure. AR-14 and AR-15 apply relationship dates at closing and evaluation, respectively. AR-19 reads and traces `hvcre_dwelling_share_min_pct`.
- AR-16 adds coverage for each non-exempt building on a collateral link. AR-12 counts property named in a use of proceeds. The open issues record limits for both rules, shared farm income in AR-14, and similar entity participation in AR-10.
- Parameter checks, rule reads and strict trace coverage passed. The separate context check still reports existing review lane and touch overlaps. The separate issue check still reports two errors in `e02-seed-agricultural-loader-rejects-expected-csv.md`. The separate catalog check still reports eight errors for unchanged code sets and specification references. This step did not change those files or checks.

## Resume notes

(none)
