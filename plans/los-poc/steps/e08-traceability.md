---
id: e08-traceability
status: pending
depends_on: [e07-controls]
touches:
  - src/**
  - tests/**
  - data/reference/**
  - docs/spec/deferred.csv
  - docs/traceability.md
  - docs/spec/issues/e08-traceability-*.md
lane: integration
gate: python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Close the traceability: every specification ID has code and a test, or a recorded reason

`scripts/trace.py` reads the IDs of the specification and the markers in code, data and tests. This step makes the two agree, honestly.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part I (the requirement tables) and Part II section 12.
- `plans/los-poc/architecture.md`: section 4.
- `scripts/trace.py` (the docstring).

## Change

- Run `python3 scripts/trace.py coverage` and `python3 scripts/trace.py reqs`. For each ID that is `missing`:
- (1) If code or a data row already carries out the ID: add the marker there (`@implements(...)`, or the ID in a `spec_id` cell). Read the requirement and the code first. A marker is a claim that this code implements this requirement; a false claim is worse than a gap.
- (2) If a rule-like ID has code and no test: write the test.
- (3) If the proof of concept does not build it: add a row `id,reason` to `docs/spec/deferred.csv` (create the file with that header). The reason says why, in one sentence, and what a real system needs. Expected groups: CECL (183 to 197), the Call Report and capital reporting details (216 to 225), FATCA (176 to 182), parts of ICFR that are procedures and not software. Do not defer an ID of the kinds AR, DL, G, N, IC, AT.
- Write an issue file for each group of deferred IDs (kind `gap`): the specification should say which requirements are out of scope for a first release.
- `docs/traceability.md`: a short introduction (what the table is, how the markers work, how to check: the two commands) and then the output of `python3 scripts/trace.py matrix`. Write the file with the Write tool from the command output; do not edit the table by hand.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- The two strict commands pass.
- No marker was added to code that does not carry out the ID. List in the record each marker that you added and why.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
