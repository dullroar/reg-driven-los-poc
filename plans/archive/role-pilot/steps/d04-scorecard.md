---
id: d04-scorecard
status: done
depends_on: [d03-report-use]
touches:
  - src/los/services/scorecard.py
  - src/los/operations/underwriting.py
  - src/los/operations/decisions.py
  - src/los/workflow/decision.py
  - src/los/services/decision.py
  - data/reference/parameters/d04-scorecard.csv
  - data/reference/attributes.d/d04-scorecard.csv
  - data/reference/code_sets.d/d04-scorecard.csv
  - data/reference/scorecard_reasons.csv
  - tests/services/test_scorecard.py
  - tests/services/test_decision.py
  - tests/api/test_scorecard.py
  - tests/api/test_decisions.py
  - tests/test_catalog.py
  - docs/spec/issues/d04-scorecard.md
  - data/reference/system_tables.d/d04-scorecard.csv
  - tests/api/operation_roles.d/d04-scorecard.csv
lane: none
gate: python3 scripts/dev.py test tests/services tests/api tests/workflow tests/acceptance && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T23:16:25Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Add the scorecard: a recommendation for a small loan, and the basis of a decision

## Why

The owner asked how the product handles scored loans. It does not: each decision is the act of a person, with no score (finding F-17). A lender scores small loans and analyses the other loans. This step adds the scored path, in the smallest form that shows the duties of the Fair Credit Reporting Act.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-4. It gives the parameters and the rules. Follow it.
- Specification section 3.11 (the credit decision, the denial reasons: "failed to score" is not a reason), IC-1, CD-2, requirement 042.
- The records of steps `d01-bureau` and `d03-report-use`.
- `src/los/services/underwriting.py`, `src/los/operations/underwriting.py`, `src/los/workflow/decision.py`, `src/los/services/decision.py`, `src/los/operations/decisions.py`.
- The code set `DenialReason` in `data/reference/code_sets.csv`.

## Change

- Write the tests first.
- Add the four parameters of D-4 in `data/reference/parameters/d04-scorecard.csv`, with the source "invented for the demonstration".
- Write `src/los/services/scorecard.py`: a pure function that takes the amount, the scores of the borrowers who are individuals and the parameters, and gives `approve`, `refer`, `decline` or `not_scored`, with the reason in one sentence. The lowest score of the borrowers decides. `not_scored` is the answer when the scorecard is off, the amount is over the limit, a borrower is not an individual, or a borrower has no score.
- Add `data/reference/scorecard_reasons.csv`: each key factor code of the bureau (step `d01-bureau`) with the `DenialReason` code that it becomes. A recommendation `decline` carries the reasons of the lowest score, in order, as denial reason codes.
- Add the operation `underwriting.scorecard` (`GET`, roles `loan_officer`, `underwriter`, `approver`, `compliance`, `examiner`) for one credit request: the recommendation, the reason, the scores that it read and the limits that it used.
- Add to the credit decision, in `data/reference/attributes.d/d04-scorecard.csv` and `code_sets.d/d04-scorecard.csv`: `decision_basis` (`scored` or `judgmental`) and `credit_narrative` (text, requirement 042).
- `decisions.record` takes an optional `decision_basis` and an optional `credit_narrative`. With the basis `scored`, the service checks that the decision is equal to the recommendation (`approve` or `decline`; a `refer` cannot be `scored`), names the credit reports that the scorecard read as used in the decision (step `d03-report-use`), and takes the denial reasons of the scorecard when the caller gives none. If the check fails, it refuses the call and says why. With no basis, the basis is `judgmental`.
- Each control stays: the delegated authority (IC-1), the separation of duties (CD-2), gate G-03.
- Add the operation `underwriting.record_narrative` (`POST`, role `underwriter`): the analyst writes or changes the credit narrative before the decision.
- Write the issue file: the specification has no scored decision. Say what you built, and that a scored recommendation is not a decision.

## Do not change

- The outcome of a rule. A gate. Files outside `touches`. The `gate` command.

## Done when

- A test proves each of the four recommendations, and that a scored denial carries specific reasons.
- A test proves that a scored approval over the delegated authority of the user is refused.
- The gate passes.

## Record

2026-12-07. Done. Each command of the gate passed, run one at a time, after `python3 scripts/dev.py fmt`:

- `python3 scripts/dev.py test tests/services tests/api tests/workflow tests/acceptance`: 807 passed.
- `check_catalog.py`, `check_parameters.py`, `check_issues.py`, `check_api_parity.py`: 0 problems.
- `trace.py coverage --strict`: 129 of 129 done. `trace.py reqs --strict`: 194 done, 31 deferred.
- `python3 test-cases/run.py`: 23 of 23 cases passed.
- `python3 scripts/dev.py check`: lint passed, 2327 tests passed.

What later steps need:

- `underwriting.scorecard` is `GET /credit-requests/{credit_request_id}/scorecard`. `recommendation` is `approve`, `refer`, `decline` or `not_scored`. `amount` is the total of all credit requests of the application.
- `underwriting.record_narrative` is `POST /applications/{application_id}/underwriting/narrative`, body `credit_narrative`. It gives 409 after the decision. `underwriting.get` gives `credit_narrative`.
- `decisions.record` takes `decision_basis` and `credit_narrative`. `decisions.get` gives both. A decision with no `credit_narrative` in the call keeps the narrative on file.
- A `scored` decision that the scorecard does not support gives 422 `invalid_fact`. The message says why.
- `DenialReason` has nine new codes, one for each key factor of the bureau. The decision screen lists them with the other codes (for `d05-decision-screen-scored`).
- Only a score with the model name and version of the bureau parameters counts. A report that a user typed with another model gives `not_scored`.
- The demonstration data (`g03`, `g04`): a borrower needs `party_kind` `individual`, a tax ID and a pulled report. The last three digits of the tax ID choose the score.
- Decision D-4 says "the amount of a credit request". This step uses the total of the application (the more restrictive reading).
- Readings that the specification does not give: `docs/spec/issues/d04-scorecard.md`.
- No table or column is new, so there is no `system_tables.d` file.
- `v02-sync-and-walk`: the new operations, fields, attributes and codes are not yet in the generated documents.

## Resume notes

(none)
