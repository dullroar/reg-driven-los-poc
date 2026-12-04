---
id: h05-api-decision
status: done
depends_on: [h01-api-core, c17-services-review, h05a-decision-services]
touches:
  - src/los/operations/gates.py
  - src/los/operations/underwriting.py
  - src/los/operations/decisions.py
  - src/los/operations/reviews.py
  - tests/api/test_decisions.py
  - tests/api/test_reviews.py
  - docs/spec/issues/h05-api-decision-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_decisions.py tests/api/test_reviews.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require gates.check underwriting.get underwriting.record_standards underwriting.add_exception decisions.record decisions.get decisions.record_compensating_control decisions.approve_compensating_control decisions.confirm_reasons decisions.send_notice decisions.record_notice_receipt decisions.accept_counteroffer decisions.reject_counteroffer decisions.accept_commitment decisions.commitment_not_accepted reviews.request reviews.schedule_committee reviews.request_evaluation reviews.evaluator_list_sent reviews.evaluator_engaged reviews.committee_decision
claimed_by: claude sonnet
claimed_at: "2026-12-04T20:20:20Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the operations for underwriting, the credit decision, the notice of action and credit review

The acts where a gate or a control can say no. Each refusal comes back as data: the blockers of the gate with the specification ID behind each one, or the control that the act would break.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.11, 6.1, 7.3, 10 and test AT-22.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `gates.check` | GET | `/applications/{application_id}/gates/{gate_id}` | any user | The result of one gate (G-01 to G-07) now: `passed` and the blockers. It changes nothing. |
| `underwriting.get` | GET | `/applications/{application_id}/underwriting` | underwriter, approver | `services.underwriting.get` (step `h05a`): the standard results and the exceptions on file. |
| `underwriting.record_standards` | POST | `/applications/{application_id}/underwriting/standards` | underwriter, approver | `services.underwriting.record_standards` (step `h05a`): a list of `standard`, `measured`, `threshold`, `met`. |
| `underwriting.add_exception` | POST | `/applications/{application_id}/underwriting/exceptions` | underwriter, approver | `services.underwriting.add_exception` (step `h05a`). |
| `decisions.record` | POST | `/applications/{application_id}/decision` | underwriter, approver | `services.decision.decide`: `decision`, `risk_rating`, ranked `reasons` (codes of `DenialReason`, never free text), counteroffer terms. |
| `decisions.get` | GET | `/applications/{application_id}/decision` | any user | The decision on file with its reasons, its approver and the state of the notice of action. |
| `decisions.record_compensating_control` | POST | `/applications/{application_id}/compensating-controls` | any user | `services.decision.request_compensating_control` (step `h05a`), for a duty pair that one user did. The control is pending until another user approves it. |
| `decisions.approve_compensating_control` | POST | `/compensating-controls/{control_id}/approve` | any user | `services.decision.approve_compensating_control` (step `h05a`). The approver is the user of the call and must be another user. |
| `decisions.confirm_reasons` | POST | `/decisions/{decision_id}/confirm-reasons` | any user | `services.decision.confirm_reasons` (step `h05a`). The reviewer must not be the decider. |
| `decisions.send_notice` | POST | `/decisions/{decision_id}/notice` | any user | `send_notice_of_action` (gate G-04, then N-01). |
| `decisions.record_notice_receipt` | POST | `/applications/{application_id}/decision/notice-receipt` | any user | `record_notice_receipt` with `received_on`. |
| `decisions.accept_counteroffer` | POST | `/applications/{application_id}/counteroffer/accept` | any user | `accept_counteroffer`. |
| `decisions.reject_counteroffer` | POST | `/applications/{application_id}/counteroffer/reject` | any user | `reject_counteroffer`. |
| `decisions.accept_commitment` | POST | `/applications/{application_id}/commitment/accept` | any user | `accept_commitment`. |
| `decisions.commitment_not_accepted` | POST | `/applications/{application_id}/commitment/not-accepted` | any user | `commitment_not_accepted`. |
| `reviews.request` | POST | `/applications/{application_id}/review` | any user | `request_review` with `received_on`. The result says `timely` true or false, and the reason. |
| `reviews.schedule_committee` | POST | `/applications/{application_id}/review/committee` | any user | `schedule_committee`: `meeting_date`, optional `applicant_waived_notice`. |
| `reviews.request_evaluation` | POST | `/applications/{application_id}/review/evaluation` | any user | `request_independent_evaluation`. |
| `reviews.evaluator_list_sent` | POST | `/applications/{application_id}/review/evaluation/list-sent` | any user | `evaluator_list_sent`. |
| `reviews.evaluator_engaged` | POST | `/applications/{application_id}/review/evaluation/engaged` | any user | `evaluator_engaged`. |
| `reviews.committee_decision` | POST | `/applications/{application_id}/review/decision` | any user | `committee_decision`: `upheld`, `reasons`. |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- No operation of this step returns monitoring information, and no module of this step imports `los.monitoring`. `decisions.get` and `underwriting.get` hold the one line `monitoring_information` with the text `held apart from the credit file`.
- `decisions.record` by a user with no authority for the amount is 403 `control`, and nothing is recorded. A decision while gate G-03 blocks is 409 `gate_blocked` with the blockers.
- A request for review that is out of time is not an error: the status is 200 and the result says `timely: false` (specification test AT-16).
- Tests: `gates.check` of G-03 on a seeded application lists blockers with specification IDs; a decision with no authority is 403 and writes nothing; one user can not decide and confirm the reasons; the notice of action is stored and its receipt starts the review clock; the values of AT-16 through the API (notice received 2027-04-05: a request on 2027-05-05 is timely, on 2027-05-06 it is not, and the state does not change); a committee date that leaves less than the notice period is refused; no result of `decisions.get` or `underwriting.get` holds a value of the restricted store (record monitoring values with `los.monitoring.record` in the test, then search the JSON text). Use `pytest.mark.operation`, not an `AT-` mark.
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- No result of this step holds a value of the restricted store.
- The gate passes.

## Record

Gate: the `gate` command of this file. Result on 2026-12-04: `tests/api/test_decisions.py` and `tests/api/test_reviews.py` pass (33 tests); `python3 scripts/dev.py check` passes (1571 tests); `check_api_parity.py --require ...` reports 0 problems.

Files: `src/los/operations/gates.py`, `underwriting.py`, `decisions.py`, `reviews.py`. The docstring of each handler is the contract. A list of the results:

| Operation | Result |
| --- | --- |
| `gates.check` | `{application_id, gate_id, passed, blockers: [{code, text, spec_id}]}`. The query gives the gate values: G-01 `credit_request_id`, `fee_type`; G-02 `credit_request_id`; G-03 `decision`; G-04 `decision_id`; G-05 `consummation_date`; G-06 `disbursement_id`; G-07 `loan_id`. |
| `underwriting.get` | `{application_id, standards: [{standard, measured, threshold, met}], exceptions: [{standard, compensating_factors}], monitoring_information}` |
| `underwriting.record_standards` | `{ok, application_id, count}` |
| `underwriting.add_exception` | `{ok, application_id, exception_id}` |
| `decisions.record` | `{application_id, status, decision_id}`. Body: `decision`, `risk_rating`, `reasons`, `counteroffer_terms`, `counteroffer_expires_at`, `applicant_requested_lower_amount`, `approved_terms`. |
| `decisions.get` | `{application_id, status, decision_id, decision, decided_at, decided_by, authority_basis, risk_rating, standards, exceptions, reasons: [{rank, code}], counteroffer_terms, counteroffer_expires_at, reasons_reviewed_by, notice: {sent, communication_ids, sent_at, received_at, receipt_basis}, monitoring_information}`. 404 when no decision is on file. |
| `decisions.record_compensating_control` | `{ok, application_id, request_id, status: "pending"}` |
| `decisions.approve_compensating_control` | `{ok, request_id, control_id, status: "approved"}`. The path value `{control_id}` is the ID of the request. |
| `decisions.confirm_reasons` | `{ok, decision_id, application_id}` |
| `decisions.send_notice` | `{ok, decision_id, application_id, status, communication_ids}` |
| `decisions.record_notice_receipt` | `{ok, application_id, communication_id, received_on}` |
| `decisions.accept_counteroffer`, `reject_counteroffer`, `accept_commitment`, `commitment_not_accepted` | `{ok, application_id, status}` |
| `reviews.request` | `{ok, application_id, status, timely, reason}` |
| `reviews.schedule_committee` | `{ok, application_id, status, meeting_date}` |
| `reviews.request_evaluation` | `{ok, application_id, status}` |
| `reviews.evaluator_list_sent` | `{ok, application_id, status, evaluators}` |
| `reviews.evaluator_engaged` | `{ok, application_id, status, evaluator}` |
| `reviews.committee_decision` | `{ok, application_id, status, upheld, communication_ids}` |

Decisions for later steps:

- A refusal of gate G-03 (`decisions.record`) or G-04 (`decisions.send_notice`) is 409 `gate_blocked`. The operation catches the `ControlError` that has the gate ID in `spec_ids`, runs the gate again and returns its blockers. A decision in a state that does not allow it (for example `received`) is 409 `workflow`, because the state machine refuses before the gate runs.
- The notice of action (N-01) needs the parameter `institution_address`. The demonstration parameters do not set it, so a live demonstration must set it before `decisions.send_notice` works.
- `decisions.record` takes no `standards` in its body. The standards come from `underwriting.record_standards`.

## Resume notes

Orchestrator, 2026-12-04. Two attempts stopped as blocked, correctly: four operations had no service function (see `docs/spec/issues/h05-api-decision-missing-service-functions.md`). The orchestrator added step `h05a-decision-services`, which writes them, and this step now depends on it. The table above names the function of each of the four. Decision on the compensating control: two acts (request, then approval by another signed-in user), because over an API a body that names another user as the approver is not a control. Read the `Record` section of `h05a` for the signatures.
