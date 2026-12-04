---
id: h09-headless-scenario
status: pending
depends_on: [h03-api-applications, h04-api-compliance, h05-api-decision, h06-api-closing, h07-api-reports, h08-api-admin]
touches:
  - tests/api/test_headless_scenario.py
  - tests/api/test_api_complete.py
  - examples/headless_client.py
  - examples/README.md
  - src/los/operations/extra_h09.py
  - tests/api/test_extra_h09.py
  - src/los/operations/**
  - tests/api/**
  - docs/spec/issues/h09-headless-scenario-*.md
lane: integration
gate: python3 scripts/dev.py test tests/api && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Prove the headless product: one loan from first contact to booking by the API alone

The proof that the product needs no screen. One test takes a consumer rural home loan from the first contact to a booked loan with HTTP calls to the API alone: no screen, no service function, no direct write to the database. Where the path stops because the API can not do an act, that is a gap in the API: this step closes it.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 6.1 (the state diagram) and section 7 (the waiting periods).
- `plans/los-poc/architecture.md`: section 13.
- `data/seed/s01-rural-home/`: the facts of a rural home loan. Use them as the model for the data that the test sends.
- The step files `h01` to `h08` (their `Record` sections list each operation with the shape of its result), and `python3 scripts/dev.py los api list`.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `tests/api/test_headless_scenario.py`: one test function, in clear stages with a comment at each stage. It uses only the fixture `api` (and `user_with`). It imports nothing from `los` except what the fixture needs. Stages: (1) a loan officer makes the application, adds the party, the credit request with its purposes, the collateral with its structure and address, and the facts that completeness needs, with `facts.record`; (2) the six TRID elements are on file and `deadlines.list` shows the Loan Estimate deadline; send the Loan Estimate, record its receipt, record the intent to proceed; (3) valuation ordered, completed, relied on, and its copy delivered; pricing; (4) complete, then the decision by a user with authority, the reasons confirmed by a second user, the notice of action sent, the commitment accepted; (5) move the clock with `clock.set` past each waiting period that `closing.get` names; send the Closing Disclosure and record its receipt; (6) when `closing.get` has no blocker: the executed terms, consummation, the disbursement by two users, the booking; (7) `applications.get` says `booked`, `loans.snapshot` returns the snapshot, and `events.list` has the events of the path in order.
- At each stage, assert the status code and the new state. When a gate blocks, read the blockers from the answer and satisfy each one with an API call. The test must not skip a gate.
- Mark the test with `pytest.mark.operation(...)` for the operations that it calls.
- If the path needs an act that no operation gives, add the operation: in the module of its area when the area exists (applications, valuations, determinations, deadlines, events, notices, fees, gates, underwriting, decisions, reviews, closing, disbursements, loans), else in `src/los/operations/extra_h09.py`, with a test. Do not put logic in an operation: when the service or process function itself is absent, write that in `Resume notes` and stop as blocked.
- `tests/api/test_api_complete.py`: (a) `scripts/check_api_parity.py`, loaded as a module from its path, reports no problem for this repository; (b) each operation of `all_operations()` has a route in the OpenAPI document of `create_api_app`.
- `examples/headless_client.py`: a small client for a reader, with the standard library only (`urllib.request`, `json`). A class `LosClient(base_url, user, send=None)` with `get(path, **query)` and `post(path, body=None)`; it adds `/api/v1` and the header `X-LOS-User`, and returns `(status, data)`. `send(method, url, headers, body) -> (status, body_bytes)` is the transport; the default uses `urllib`. A function `first_steps(client) -> list[str]` reads `system.about`, lists the operations, makes an application, adds a party and reads the deadlines, and returns one line of text for each call. `main()` runs it against a server (`--url`, default `http://127.0.0.1:8000`; `--user`) and prints the lines. In the scenario test file, a second test runs `first_steps` with a `send` function over the test client, so that the example is proven and no server starts in the gate.
- `examples/README.md`: how to start `los serve-api`, how to run the example, and the same first call with `curl` as one line.
- Write a specification issue (kind `improvement`) if the path showed a fact, an event or a gate condition that the specification needs and does not name.

## Do not change

- The test must not import `los.services`, `los.workflow`, `los.facts` or `los.db`, and must not open the database file.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- h01: the registry, the API application, the fixture `api`.
- h02 to h08: the operations of each area.

## Done when

- The test reaches `booked` with API calls alone.
- `python3 scripts/check_api_parity.py` passes.
- The record lists each operation that this step added, and each gate that the test had to satisfy.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). List each operation that you added.

## Resume notes

(none)
