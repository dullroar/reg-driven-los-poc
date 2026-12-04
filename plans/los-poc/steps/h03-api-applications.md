---
id: h03-api-applications
status: pending
depends_on: [h02-api-facts, c16-services-intake]
touches:
  - src/los/operations/applications.py
  - src/los/operations/valuations.py
  - tests/api/test_applications.py
  - tests/api/test_valuations.py
  - docs/spec/issues/h03-api-applications-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_applications.py tests/api/test_valuations.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require applications.list applications.create applications.get applications.add_party applications.add_credit_request applications.add_collateral applications.add_child applications.price applications.intent_to_proceed applications.mark_incomplete applications.items_supplied applications.mark_complete applications.withdraw parties.search valuations.order valuations.complete valuations.rely_on
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the operations for intake: applications, parties, credit requests, collateral, pricing, valuations

The acts of a loan officer as operations: take an application, add the parties, the credit requests with their purposes, the collateral and the pricing, and move the application to underwriting.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 2, 3.1 to 3.7 and 6.1.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `applications.list` | GET | `/applications` | any user | The work list: each application with status, principal applicant, amount, next legal deadline and count of open tasks. Query: `status` (optional). |
| `applications.create` | POST | `/applications` | loan_officer | `create_application`. Body: `channel`, optional `received_at`. |
| `applications.get` | GET | `/applications/{application_id}` | any user | The overview: status, the transitions that the state diagram allows now, parties with roles, credit requests with purpose rows, collateral with lien position, pricing, open tasks. |
| `applications.add_party` | POST | `/applications/{application_id}/parties` | loan_officer | `add_party`: an existing `party_id` or the facts of a new party; `role`, `liability`, `signs_note`. |
| `applications.add_credit_request` | POST | `/applications/{application_id}/credit-requests` | loan_officer | `add_credit_request`: `facts` and `purposes` (a list of purpose rows that must sum to the requested amount). |
| `applications.add_collateral` | POST | `/credit-requests/{credit_request_id}/collateral` | loan_officer | `add_collateral`: the collateral facts and the link facts. |
| `applications.add_child` | POST | `/entities/{entity}/{entity_id}/children/{child_entity}` | any user | Make one child entity of a parent with its first facts: a structure, an address, a prior lien, a financial statement, an income line, a credit report, a credit score, a fee. Body: `values`, `source`, optional provenance fields as in `facts.record`. |
| `applications.price` | POST | `/credit-requests/{credit_request_id}/pricing` | loan_officer | `services.pricing.price`: the pricing terms; returns the derived APR, APOR and rate spread, or the EIR, when they exist. |
| `applications.intent_to_proceed` | POST | `/applications/{application_id}/intent-to-proceed` | loan_officer | `record_intent_to_proceed`. |
| `applications.mark_incomplete` | POST | `/applications/{application_id}/incomplete` | loan_officer | `mark_incomplete` with the list of missing items. |
| `applications.items_supplied` | POST | `/applications/{application_id}/items-supplied` | loan_officer | `items_supplied`. |
| `applications.mark_complete` | POST | `/applications/{application_id}/complete` | loan_officer | `mark_complete`. |
| `applications.withdraw` | POST | `/applications/{application_id}/withdraw` | loan_officer | `withdraw`. |
| `parties.search` | GET | `/parties` | any user | Find parties by a part of the legal name (query `q`), to add an existing party. |
| `valuations.order` | POST | `/collateral/{collateral_id}/valuations` | any user | `order_valuation`. |
| `valuations.complete` | POST | `/valuations/{valuation_id}/complete` | any user | `complete_valuation` with its facts. |
| `valuations.rely_on` | POST | `/valuations/{valuation_id}/rely-on` | any user | `mark_relied_on`. |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- `applications.add_child` accepts only a child entity that the catalog lists for the parent, and never a restricted entity. It makes the ID with `new_id()` and records the facts through `services.facts.record_facts`.
- `applications.get` lists `allowed_transitions` from the state diagram of `los.workflow.states`: a client (and a screen) offers only those acts.
- A transition that the diagram does not allow is 409 `workflow`. Purpose rows that do not sum to the amount are 422 `invalid_fact`.
- Tests: by the API alone, make an application, add a party, a credit request with purposes and a collateral, record the facts that completeness needs, and reach the status `underwriting`; the purpose sum refusal; `applications.get` of the seeded scenario `s01-rural-home` shows its parties and requests; `applications.withdraw` twice gives 409 the second time; a user with no `loan_officer` role gets 403 on `applications.create`; the valuation path (order, complete, rely on).
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- The path of scenario `s01-rural-home` can be entered from an empty application with API calls alone.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). List each operation with the shape of its result, for the screen steps.

## Resume notes

(none)
