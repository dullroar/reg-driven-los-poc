---
id: h06-api-closing
status: done
depends_on: [h01-api-core, c13-closing, c17-services-review]
touches:
  - src/los/operations/closing.py
  - src/los/operations/disbursements.py
  - src/los/operations/loans.py
  - tests/api/test_closing.py
  - docs/spec/issues/h06-api-closing-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_closing.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require closing.get closing.record_executed_terms closing.consummate disbursements.list disbursements.authorize disbursements.change_payee disbursements.release loans.book loans.snapshot
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:39:01Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the operations for closing, disbursement and booking

The last acts of origination as operations. The gates G-05, G-06 and G-07 answer as data, so a client sees each thing that is absent before it tries to close, pay out or book.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.11, 6.1, 7.3 and 10.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `closing.get` | GET | `/applications/{application_id}/closing` | any user | The blockers of gate G-05 in groups (determinations, waiting periods, disclosures, flood, stock, evidence, terms), and the approved terms beside the executed terms with each difference. |
| `closing.record_executed_terms` | POST | `/credit-requests/{credit_request_id}/executed-terms` | closer | `record_executed_terms`. |
| `closing.consummate` | POST | `/applications/{application_id}/consummate` | closer | `consummate` with `consummation_date`. Gate G-05 can block. |
| `disbursements.list` | GET | `/applications/{application_id}/disbursements` | any user | Each disbursement with its state, payee, who authorized and who released. |
| `disbursements.authorize` | POST | `/applications/{application_id}/disbursements` | funding_authorizer | Authorize a disbursement: amount and payee. Gate G-06 can block. |
| `disbursements.change_payee` | POST | `/disbursements/{disbursement_id}/payee` | funding_authorizer | `change_payee`. |
| `disbursements.release` | POST | `/disbursements/{disbursement_id}/release` | funding_releaser | `release_disbursement`. The releaser must not be the authorizer. |
| `loans.book` | POST | `/loans/{loan_id}/book` | any user | `book`: the booked terms and the classification. Gate G-07 can block. |
| `loans.snapshot` | GET | `/loans/{loan_id}/snapshot` | any user | The origination snapshot, as it was stored at booking. |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- Find the function that authorizes a disbursement, and the ID of the loan of an application, in the modules of step c13 (`src/los/workflow/closing.py`); `closing.get` returns the `loan_id` when the loan exists.
- Tests: `closing.get` of a seeded application lists the G-05 blockers in groups; `closing.consummate` while a waiting period runs is 409 `gate_blocked`; one user who has the two funding roles can not authorize and release the same disbursement (403 `control`); a booked rate that differs from the executed rate is 409 with a blocker of G-07; after booking, `loans.snapshot` returns the stored snapshot and a second read is equal.
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- A client can see each blocker of G-05, G-06 and G-07 before it tries the act.
- The gate passes.

## Record

Gate: the command in the front matter. Result on 2026-12-04: 1427 tests passed; `check_api_parity: 0 problem(s)`.

Decisions:

- Gate refusals map to 409 `gate_blocked` with `error.blockers`. `closing.consummate` and `disbursements.release` run the gate first (`check`) and raise `GateBlocked`. A duty blocker at release (`G06_AUTHORIZER_IS_RELEASER`, `G06_PAYEE_CHANGER_IS_RELEASER`) is left to the workflow function: it gives 403 `control` (203).
- `loans.book` cannot run G-07 first, because `book` records the terms in its own transaction. It catches the `ControlError` of G-07 and rebuilds the blockers from its message (`gate_blocked_from` in `closing.py`).
- Helpers in `src/los/operations/closing.py`: `require_application`, `blocker_data`, `gate_blocked_from`.

Operations and results (a blocker is `{"code", "text", "spec_id"}`):

- `closing.get` (query `consummation_date`, default today): `{application_id, status, consummation_date, passed, blockers, groups, terms, loans}`. `groups` keys: `determinations`, `waiting_periods`, `disclosures`, `flood`, `stock`, `evidence`, `terms`, `other`. `terms` items: `{credit_request_id, approved, executed, booked, differences}`; `differences` is a list of `{field, approved, executed}` or null. `loans` items: `{credit_request_id, loan_id}`.
- `closing.record_executed_terms`: `{ok, credit_request_id, term_set_id}`. Body `{terms}`.
- `closing.consummate`: `{application_id, status, loan_ids}`. Body `{consummation_date}`.
- `disbursements.list`: `{items}`; each item has `disbursement_id`, `loan_id`, `amount`, `payee`, `payee_verification`, `authorized_by`, `released_by`, `released_at`, `nominal`, `payee_changed_by`, `state` (`authorized` or `released`) and `blockers` (G-06 for the calling user as releaser).
- `disbursements.authorize`: `{ok, disbursement_id, loan_id}`. Body `{loan_id, amount, payee, payee_verification?, purpose_allocation_id?, nominal?}`.
- `disbursements.change_payee`: `{ok, disbursement_id}`. Body `{payee, payee_verification, reason}`.
- `disbursements.release`: `{ok, disbursement_id, status}`.
- `loans.book`: `{ok, loan_id, status}`. Body `{booked_terms, classification}`.
- `loans.snapshot`: `{loan_id, written_at, written_by, content}`; 404 before booking.

## Resume notes

(none)
