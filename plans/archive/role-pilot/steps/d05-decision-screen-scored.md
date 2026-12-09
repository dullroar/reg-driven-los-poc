---
id: d05-decision-screen-scored
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-08T03:45:35Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Show the scorecard and the credit narrative on the decision screen

## Why

The credit analyst and the approver need to see if a credit request is scored, what the scorecard recommends, and the credit narrative of a judgmental decision.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md` and `plans/archive/role-pilot/reference/decisions.md`, D-4.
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

2026-12-07. Done. The gate passed after `python3 scripts/dev.py fmt`:

- `python3 scripts/dev.py test tests/web`: 383 passed.
- `python3 scripts/check_api_parity.py`: 0 problems.
- `python3 scripts/dev.py check`: lint passed, 2752 tests passed.
- Also `python3 scripts/check_terms.py src/los/web/templates/decision`: 0 problems.

Two texts differ from the step text. The glossary does not allow the word "file" in this sense, and the text test refuses it:

- The screen says "No credit narrative is on record.", not "No credit narrative is on file.".
- The heading of the part stays "Recorded decision" (step `t05-screens-decision`), not "Decision on file".

What later steps need (job aids `j03` and `j07`, demonstration `g03`):

- The decision screen has the parts "Scorecard" and "Credit narrative" before "Record the decision".
- The recommendations are "Approve", "Send to a Credit Analyst", "Decline" and "Not scored".
- The button "Decide as the scorecard recommends" shows in the status underwriting, for "Approve" or "Decline", to a role that may record a decision. The user gives the risk rating. For an approval, the user can also give the approved terms.
- The button of the narrative is "Save the credit narrative". The form shows before the decision, to the Credit Analyst.
- Before the decision, only the roles of `underwriting.get` read the narrative. After the decision, each role of the page reads the copy that the decision keeps.
- A scored decision with no narrative says: "The decision is a scored decision. It has no credit narrative."
- No operation, table or column is new. Thus there is no `operation_roles.d` file and no `system_tables.d` file.

A problem in the tests, outside `touches` and not repaired: when a web test that gets a credit report is the first test of a process (for example with `-k`), the pull gives 409 "The event type 'determinations_changed' is not known.". The probable cause: the fixture `db_path` of `tests/web/conftest.py` loads the reference data before the application imports the loader of the event types. The full test files and the gate pass.

## Resume notes

(none)
