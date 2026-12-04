---
id: h04-api-compliance
status: done
depends_on: [h01-api-core, c17-services-review, c06-deadlines-conditions]
touches:
  - src/los/operations/determinations.py
  - src/los/operations/deadlines.py
  - src/los/operations/events.py
  - src/los/operations/notices.py
  - src/los/operations/fees.py
  - tests/api/test_determinations.py
  - tests/api/test_deadlines_events.py
  - tests/api/test_notices_fees.py
  - docs/spec/issues/h04-api-compliance-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_determinations.py tests/api/test_deadlines_events.py tests/api/test_notices_fees.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require determinations.list determinations.get determinations.run determinations.request_override determinations.approve_override deadlines.list events.list tasks.list tasks.close notices.applicable notices.preview notices.send notices.communication notices.record_receipt fees.charge
claimed_by: ""
claimed_at: ""
evidence: "gate passed 2026-12-04: 23 step tests, dev.py check (1432 tests), check_api_parity 0 problems"
---

# Write the operations for determinations, deadlines, events, tasks, notices and fees

What the regulations decided about an application, and why, for a client with no screen: each rule outcome with its reasons and inputs, each legal deadline with its clock, each notice with its stored text.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.9, 5, 6.2, 7 and 8.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `determinations.list` | GET | `/applications/{application_id}/determinations` | any user | Each current determination: rule, subject, outcome, rationale, citations, and the override when one exists. |
| `determinations.get` | GET | `/determinations/{determination_id}` | any user | One determination: details, the facts that the rule read, the parameter versions, the earlier outcomes, the older versions, the override record. |
| `determinations.run` | POST | `/applications/{application_id}/determinations/run` | any user | `run_rules`: evaluate the rules again. |
| `determinations.request_override` | POST | `/determinations/{determination_id}/override` | any user | Ask for an override: `outcome`, `reason`. |
| `determinations.approve_override` | POST | `/overrides/{override_id}/approve` | any user | Approve an override. The approver must be another user (403 `control`). |
| `deadlines.list` | GET | `/applications/{application_id}/deadlines` | any user | `legal` (class M rows) and `internal_warnings` (class O rows) as two lists; `earliest_consummation` with the rows that give it; `conditions` before closing with their state. |
| `events.list` | GET | `/applications/{application_id}/events` | any user | The event log, newest first, with the two times and the actor. |
| `tasks.list` | GET | `/applications/{application_id}/tasks` | any user | The tasks. Query: `status` (default `open`). |
| `tasks.close` | POST | `/tasks/{task_id}/close` | any user | `close_task`. |
| `notices.applicable` | GET | `/applications/{application_id}/notices` | any user | Each notice that applies now (from the open deadline rows and the determinations), with its deadline. |
| `notices.preview` | GET | `/applications/{application_id}/notices/{notice_id}/preview` | any user | The text that the notice would have now. It stores nothing. |
| `notices.send` | POST | `/applications/{application_id}/notices/{notice_id}/send` | any user | Send one notice through its function in `services.disclosures` or `services.decision`. Body: `recipient_party_id`, `method`, optional `valuation_id`. |
| `notices.communication` | GET | `/communications/{communication_id}` | any user | A stored communication: the text exactly as sent, and the data snapshot. |
| `notices.record_receipt` | POST | `/communications/{communication_id}/receipt` | any user | Record that the recipient got it (`received_on`, `evidence`), through the receipt function of the notice. |
| `fees.charge` | POST | `/applications/{application_id}/fees` | loan_officer | Charge a fee through `los.workflow.fees`. Gate G-01 can block it (409 `gate_blocked`). |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- `deadlines.list` never mixes the two classes: an internal warning is not a legal deadline (specification DL-R1). Each row has the due date, the status, the trigger event, the calendar and the citation.
- `notices.send` has one small table from the notice ID to the service function. A refusal (no consent to electronic delivery, a gate) is the error of the table in architecture section 13.1.
- Tests: the determinations of a seeded application show AR-01 and AR-03; `determinations.get` lists a fact that the rule read; an override that the same user approves is 403 `control` and with a second user works; class O rows are only in `internal_warnings`; send N-03 and read the stored text; record a receipt; acceptance test AT-21 by the API: an appraisal fee before the Loan Estimate is received is 409 `gate_blocked` with a blocker that names G-01, and a credit report fee is 200 (use `pytest.mark.operation`, not an `AT-` mark).
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- A client can read why each rule decided as it did, and can see that an internal warning is apart from the legal deadlines.
- The gate passes.

## Record

Gate: the `gate` command of this file. Result on 2026-12-04: 23 tests of the step pass, `dev.py check` passes (1432 tests), `check_api_parity.py --require ...` reports 0 problems.

Modules: `determinations.py`, `deadlines.py`, `events.py` (also `tasks.list` and `tasks.close`), `notices.py`, `fees.py` in `src/los/operations/`. The shape of each result is in the docstring of its handler.

Decisions for later steps:

- A test that loads the seed must import `los.workflow.events` first, so that the loader for event types is registered.
- `determinations.approve_override`: optional body `authority`. The default is the roles of the approver.
- `deadlines.list`: `conditions` come from the rows with method `condition` and the rows that have a predicate in `los.deadlines.conditions.PREDICATES`. Each has `state` `open`, `met` or `not_applicable`.
- `notices.send`: a table `NOTICES` in `notices.py` joins each notice ID to its data builder, its send function and the events that meet its deadline rows. N-02 and N-09 are not in the table (their services send them): the operations answer 400. `recipient_party_id` must be the designated recipient (400 otherwise). `valuation_id` is for N-03 only and also records the appraisal copy as delivered. N-01 uses the newest credit decision of the application.
- `notices.record_receipt`: `evidence` is the receipt basis (`actual` default, or `presumed`). The time is noon in the institution zone. A copy is refused (400).
- `fees.charge`: the operation runs gate G-01 first, so a blocked fee is 409 `gate_blocked` before the fee type is checked.
- `notices.applicable` uses open class M deadline rows and open conditions (they come from the determinations). It does not read the determinations itself.

Operations and results:

| Operation | Result |
| --- | --- |
| `determinations.list` | `{"items": [determination summary]}` |
| `determinations.get` | summary plus `details`, `facts_read`, `params_read`, `outcomes_read`, `overrides`, `earlier_versions` |
| `determinations.run` | `{"ok", "application_id", "changes": [{rule_id, subject_id, old, new}]}` |
| `determinations.request_override` | `{"ok", "override_id", "determination_id", "approved": false}` |
| `determinations.approve_override` | `{"ok", "override_id", "determination_id", "approved": true}` |
| `deadlines.list` | `{"legal", "internal_warnings", "earliest_consummation": {date, rows}, "conditions"}` |
| `events.list` | `{"items": [event]}`, newest first |
| `tasks.list` | `{"items": [task]}` (query `status`: `open`, `done`, `all`) |
| `tasks.close` | `{"ok", "task_id", "status": "done"}` |
| `notices.applicable` | `{"items": [{notice_id, title, citation, deadline_rule_id, due_at, status, sent_count}]}` |
| `notices.preview` | `{"notice_id", "template_version", "text", "data_snapshot"}` |
| `notices.send` | `{"ok", "notice_id", "communication_ids"}` |
| `notices.communication` | the stored communication, with `content` and `data_snapshot` |
| `notices.record_receipt` | `{"ok", "communication_id", "received_at"}` |
| `fees.charge` | `{"ok", "fee_id", "application_id", "credit_request_id"}` |

## Resume notes

(none)
