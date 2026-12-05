---
id: f07-review-api
status: done
depends_on: [f00-wave-review]
touches:
  - plans/los-poc/records/review/api.findings.md
  - plans/los-poc/records/review/api.tsv
  - src/**
  - tests/**
  - data/**
  - docs/spec/issues/f07-review-api-*.md
lane: integration
gate: python3 scripts/check_review.py api && python3 scripts/dev.py check
agent: codex
fallback: claude
claimed_by: codex cli-default
claimed_at: "2026-12-05T01:14:17Z"
evidence: gate passed 2026-12-05 (driver-verified)
---

# Review of api: check each finding, repair what is real

Area: the operations and the HTTP API: roles, restricted data, and that each act of a screen is an operation. A reviewer of another model family than the author checks the code against the specification. First get the findings; then judge each one with evidence; then repair the real ones.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: the sections of the area.
- `scripts/check_review.py` (the docstring: the two record files and their form).
- `plans/los-poc/waves/review-instructions.md`: what a finding is.

## Change

- Get the findings: run `python3 tools/batch_wave.py apply --wave plans/los-poc/waves/review.json --step f07-review-api`. It copies `plans/los-poc/records/review/api.findings.md` into place when the batch made one.
- If there is no draft, you are the reviewer. Read the specification sections of the area and the code, and write `api.findings.md` yourself in the form of the instruction file: `### R1 <title>`, then the specification ID, the file and line, what the specification says, what the code does, and a test that would show it. Look for: a rule row or exception that the code does not have; a threshold on the wrong side (`>` for `>=`); a day count from the wrong event or with the wrong calendar; a gate condition that is absent; a notice content item that is absent; a `Tri` `Unknown` that is treated as `N`; a derived value that a person can type; a marker that claims more than the code does; an operation that lets a role do an act that the specification keeps for another role, or that returns a value of the restricted store; an act of a screen that is not an operation. Write `No findings.` only after you looked for each of these.
- Do not trust a finding. For each one: read the code and the specification text, and where you can, write a failing test first. Then give a verdict in `api.tsv` (header `finding<TAB>verdict<TAB>action`): `confirmed` (the action names the repair and the test), `rejected` (the action says why the code is right, with the specification text), or `spec-issue` (the specification is the problem; the action names the issue file that you wrote).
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

- 2026-12-04. `python3 scripts/check_review.py api && python3 scripts/dev.py check` passed. The review, lint and format checks passed. All 1,798 tests passed in 132.90 seconds.

- Reviewed 19 batch findings. Confirmed 15, rejected 3 and recorded 1 specification issue. See `plans/los-poc/records/review/api.tsv` for the verdicts and tests.
- Use `fees.charge` to create a fee. Use the workflow operations to change decisions, loans and disbursements. An actual receipt through `notices.record_receipt` requires a `receipt_note`.
- A loan officer records a condition with a note or an existing `evidence_document_id`. An approver or compliance user can approve a valid rule outcome requested by a second user. These are interim role assignments. See `docs/spec/issues/f07-review-api-act-roles.md`.
- The new commands are `documents.record`, `documents.request_verification` (G-02) and `hmda.build`. The query `hmda.quarter` previews the open register. Use the build command to store rows.
- API parity passed for 103 operations. The separate issue check still reports two errors in the existing e02 seed issue.

## Resume notes

(none)
