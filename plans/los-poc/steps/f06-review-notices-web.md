---
id: f06-review-notices-web
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/notices-web.findings.md
  - plans/los-poc/records/review/notices-web.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f06-review-notices-web-*.md
lane: integration
gate: python3 scripts/check_review.py notices-web && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-05T00:57:04Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Review of notices-web: check each finding, repair what is real

Area: notices, services and the web screens. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f06-review-notices-web`. It copies `plans/los-poc/records/review/notices-web.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `notices-web.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `notices-web.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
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

- 2026-12-04. `python3 scripts/check_review.py notices-web && python3 scripts/dev.py check` passed. The review, lint and format checks passed. All 1,788 tests passed in 110.08 seconds.
- The review batch produced no draft (`max_tokens`). Direct review found seven confirmed defects and one specification issue. No findings were rejected. Each confirmed defect had a failing regression test before its repair.
- N-11 uses the financed counties from AR-12. Staff must identify each receiving FCS institution with the application party role `territory_notice_institution` and party kind `legal_entity`. See the open issue `f06-review-notices-web-territory-recipient`. A headless check added an institution, previewed N-11, sent it and read back the same text and recipient.
- N-09 uses the committee decision event. The send and event share a transaction. N-01 and N-09 require written delivery. A presumed receipt for a mailed TRID disclosure must match the CAL-2 date.
- Applicant TRID elements count only for an applicant or borrower role. A new applicant link also counts relevant facts already on file.
- API parity passed for all 100 operations. The separate context check reports the existing shared lane and overlapping paths for f06 and f07. The separate catalog and issue checks report the existing section 3.14 parser findings and the malformed e02 issue.

## Resume notes

(none)
