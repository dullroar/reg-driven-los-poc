---
id: d05-decision-screen-scored
status: pending
depends_on: [d04-scorecard, t05-screens-decision]
touches:
  - src/los/web/templates/decision
  - src/los/web/routes/decision.py
  - tests/web/test_decision.py
  - tests/web/test_text_decision.py
  - data/reference/system_tables.d/d05-decision-screen-scored.csv
  - tests/api/operation_roles.d/d05-decision-screen-scored.csv
lane: none
gate: python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Show the scorecard and the credit narrative on the decision screen

## Why

The credit analyst and the approver need to see if a credit request is scored, what the scorecard recommends, and the credit narrative of a judgmental decision.

## Read first

- `plans/role-pilot/reference/screen-standard.md` and `plans/role-pilot/reference/decisions.md`, D-4.
- The record of step `d04-scorecard` (the operations `underwriting.scorecard` and `underwriting.record_narrative`, the new fields of `decisions.record`).
- `src/los/web/templates/decision/show.html` and `src/los/web/routes/decision.py`.

## Change

- Write the tests first.
- Add a part "Scorecard" for each credit request: the recommendation in words, the reason, the lowest score with its range, and the limits. When the answer is `not_scored`, say why in one sentence.
- When the recommendation is `approve` or `decline`, show the act "Decide as the scorecard recommends". It records the decision with the basis `scored`. It shows only to a role that may record a decision.
- Add a part "Credit narrative": the text on file, and a form to write it for a role that may call `underwriting.record_narrative`. When a judgmental decision has no narrative, show the sentence "No credit narrative is on file."
- The part "Decision on file" shows the basis in words: "Scored decision" or "Decision by a person".
- Say in one sentence, near the scorecard, that the recommendation is not a decision and that a user with authority decides.
- Add the new parts to the text test.

## Do not change

- Files outside `touches`. The `gate` command.

## Done when

- A test proves a scored approval and a scored denial on the screen.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
