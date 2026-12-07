---
id: f03-review-deadlines
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/deadlines.findings.md
  - plans/los-poc/records/review/deadlines.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f03-review-deadlines-*.md
lane: integration
gate: python3 scripts/check_review.py deadlines && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-05T00:10:45Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Review of deadlines: check each finding, repair what is real

Area: calendars, the deadline engine and every deadline row. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f03-review-deadlines`. It copies `plans/los-poc/records/review/deadlines.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `deadlines.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `deadlines.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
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

- 2026-12-04. The gate `python3 scripts/check_review.py deadlines && python3 scripts/dev.py check` passed. The review check reported OK. Lint and format checks passed. All 1,750 tests passed.
- The batch did not supply a draft. The local review recorded 13 confirmed findings, 2 rejected findings, and 7 specification issues. The records are in `records/review/deadlines.findings.md` and `records/review/deadlines.tsv`.
- A deadline row can name more than one stop event in `stops_on`. Separate the event names with spaces. Stop order uses occurrence time. It uses event ID only to break a tie. A late send for a dated notice can leave the deadline missed and still record the send event ID.
- Use the send form of EV-11 for notice of action and the receipt form for the review window. N-01 sends can carry `decision` and `decision_id`. Appraisal copy delivery matches the `valuation_id` of the completion event.
- The DL-07b information event can carry `settlement_event_on`. Do not infer that the event fell outside the window when that date is missing.
- The API parity check passed. The seven new issue files passed the issue format check. The repository-wide issue check still reports two errors in the existing `e02-seed-agricultural-loader-rejects-expected-csv.md`. The separate context check reports shared lanes and overlapping paths among the existing review steps. This step did not change those files, lanes, or paths.

## Resume notes

(none)
