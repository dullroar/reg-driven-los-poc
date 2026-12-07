---
id: e08-traceability
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-04T23:24:18Z"
evidence: gate passed 2026-12-04 (driver-verified)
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

Gate: `python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py check`. Result: pass (1700 tests). Date: 2026-12-04.

Start state: all rule-like IDs were `done`. 47 requirements were `missing: code`.

Markers added (each in code that carries out the requirement):

- 040, 146: `_contributed_capital_pct` in `ar19_hvcre.py` (the contributed capital percent of the as-completed value).
- 057: `send_loan_estimate`. 069: `send_closing_disclosure` and `record_closing_disclosure_receipt`. 066: `send_appraisal_rights_notice` (the spec says N-03 satisfies the HPML statement).
- 073: `send_flood_notice` and `flood_notice_due_date`. 072, 074, 075: `condition_state` in `deadlines/conditions.py` (it tracks the stop events of DL-26, DL-28 and DL-17).
- 070: `corrected_disclosure_wait` (DL-06). 078: `post_consummation_correction` (DL-07b; the refund part is DL-07a, in the engine data).
- 159: AR-16 `flood` (the NFIP limit key and limit). 186: `payment_schedule`. 213: `build_batch` and `receive_batch` (IC-5). 214: `record_compensating_control`.

Deferred (32 IDs, `docs/spec/deferred.csv`): 027, 028, 038, 041, 106 to 120 (except 108, 109, 112, 115), 132, 150, 181, 182, 189, 191 to 194, 209, 215, 216, 218, 221, 223 to 225. Three issue files (kind `gap`) in `docs/spec/issues/e08-traceability-*.md`.

Note: `trace.py` does not read the `part_i` column of the deadline rule tables. A CSV marker for a requirement needs a `spec_id` column.

## Resume notes

(none)
