---
id: h01-api-core
status: done
depends_on: [a10-runtime]
touches:
  - src/los/operations/__init__.py
  - src/los/operations/registry.py
  - src/los/operations/system.py
  - src/los/operations/users.py
  - src/los/operations/clock.py
  - tests/operations/test_registry.py
  - tests/api/test_core.py
  - src/los/api/__init__.py
  - src/los/api/app.py
  - src/los/commands/serve_api.py
  - src/los/commands/api.py
  - src/los/db/schema/60_app_setting.sql
  - tests/api/conftest.py
  - docs/spec/issues/h01-api-core-*.md
lane: none
gate: python3 scripts/dev.py test tests/operations/test_registry.py tests/api/test_core.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require system.health system.about system.operations users.list users.get clock.set
claimed_by: claude sonnet
claimed_at: "2026-12-04T18:59:18Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the operation registry, the HTTP API and the headless commands

The product can run with no screens. This step writes the frame that makes it so: a registry of operations (each thing that a client can do), an HTTP API that gives one route to each operation, and commands to serve the API alone or to call an operation from the command line. The screen steps come later, and they can use only these operations.

## Read first

- `data/seed/00-institution/users.csv`.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `system.health` | GET | `/health` | no user needed | `{"status": "ok"}` when the database opens. |
| `system.about` | GET | `/about` | no user needed | The institution name (parameter `institution_name`), the time of the clock, and `clock_is_fixed`. |
| `system.operations` | GET | `/operations` | no user needed | Each operation: name, method, path, roles, public, summary, body fields. |
| `users.list` | GET | `/users` | no user needed | The demonstration users with their roles. |
| `users.get` | GET | `/users/{user_id}` | no user needed | One user. 404 when absent. |
| `clock.set` | POST | `/clock` | administrator | Set the demonstration clock (`now`), move it (`advance_days`), or go back to the system clock (`clear`). Exactly one of the three. |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- `src/los/operations/registry.py`: `operation`, `Call`, `Outcome`, `call_operation`, `open_session`, `all_operations`, `to_json`, `parse_body`, and the errors `NotFound` and `GateBlocked`, exactly as architecture section 13.1 says. The table of results and errors in that section is the contract: one function maps the error classes of the product (`FactError`, `ControlError`, `WorkflowError`, the refusal of `los.monitoring`) to it. Import an error class of a later step by name inside the function, and continue when the module is not there yet. `src/los/operations/__init__.py` exports the public names.
- The body check: a field that `body=` does not name, or a required field that is absent, is 400 `bad_request` with `fields`. Decode each value with `los.types.decode` and its type; a value that does not decode is 422 `invalid_fact`. `Object` and `List` pass as they are. `parse_body(text)` uses `json.loads` with a `parse_float` function that refuses: a number with a fraction is 400 at each depth.
- The demonstration clock: `src/los/db/schema/60_app_setting.sql` has the table `app_setting` (`key`, `value`). `open_session` builds the runtime with a `FixedClock` at the value of the key `demo_now` when it exists, else with the default clock. `clock.set` writes or deletes that key.
- `src/los/api/app.py`: `api_router(db_path=None, reference_dir=None)` and `create_api_app(db_path=None, reference_dir=None)` as architecture section 13.2 says. One route for each operation in `all_operations()`, made in a loop; each route opens a session for the request, reads the header `X-LOS-User`, the path parameters, the query string and the JSON body, calls `call_operation`, and answers with the status and the data. Set `operation_id` to the operation name, `summary`, and a description with the roles and the body fields. Turn the interactive documentation pages off (`docs_url=None`, `redoc_url=None`); keep `/api/v1/openapi.json`. This module imports from the product only `los.operations`.
- `src/los/commands/serve_api.py`: `los serve-api [--db PATH] [--host 127.0.0.1] [--port 8000]` runs uvicorn on `create_api_app`. `src/los/commands/api.py`: `los api list` (one line for each operation) and `los api call NAME [--user ID] [--path key=value]... [--query key=value]... [--body JSON] [--db PATH]`: it calls the operation in this process and prints `{"status": ..., "data": ...}` as JSON; the exit code is 0 for status 200, else 1.
- `tests/api/conftest.py`: the fixture `api`: a small object over `fastapi.testclient.TestClient(create_api_app(db))` with `get(path, user=None, **query)` and `post(path, body=None, user=None)`; `path` is the path below `/api/v1`; `user` goes to the header. The database is a temporary file with `init_db`, `load_reference` and `load_seed`, and the clock is fixed at `2027-03-01T09:00` in the institution time zone through `app_setting`. The fixture `user_with(role)` returns the ID of a demonstration user with that role.
- `tests/operations/test_registry.py` (no HTTP; register small test operations in the test and remove them after): an unknown name is 404; no user is 401; a wrong role is 403; a public operation works with no user; an unknown field, a missing field and a number with a fraction are 400; a `Money` text arrives in the handler as a `Decimal`; a text that is not money is 422; a handler that raises `FactError`, `WorkflowError`, `ControlError`, `NotFound` and `GateBlocked` gives the status and the code of the table; `to_json` of a `Decimal`, a date, a dataclass and a set.
- `tests/api/test_core.py`: each operation of this step over HTTP; `system.operations` lists each registered operation, and `openapi.json` has a route with that `operationId` for each one; `clock.set` by a loan officer is 403 and by an administrator moves the time that `system.about` shows; the headless proof: a new Python process that imports `los.api.app` and makes the application has no module of `los.web` in `sys.modules` (run it with `subprocess` and `sys.executable`); `los api call system.health` prints status 200.
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/dev.py los api list` prints the six operations. `python3 scripts/dev.py los serve-api --help` works. Do not start a server in the gate.
- The gate passes.

## Record

Gate: the `gate` command in the front matter. Result on 2026-12-04: pass (28 step tests; 1145 tests in `check`; `check_api_parity.py` 0 problems).

Decisions for later steps:

- `session` in `call_operation(session, ...)` is the `Runtime`. `open_session` yields it.
- `los.operations` exports `operation`, `Call`, `Outcome`, `Operation`, `call_operation`, `open_session`, `all_operations`, `to_json`, `parse_body`, `error_outcome`, `NotFound`, `GateBlocked`, `BadRequest`.
- `BadRequest(message, fields)` is an addition: a handler raises it for a call that is not well formed (400 `bad_request`). `parse_body` raises it too.
- `GateBlocked(result)` reads `result.blockers`; each blocker has `code`, `text`, `spec_id` (attribute or dict key).
- `RestrictedError` (from `los.errors`) maps to 403 `restricted`. Any other `LosError` is not mapped: it is a 500.
- `all_operations()` and `call_operation()` import each module of `los.operations` first. A test that adds an operation must call `all_operations()` before it saves the registry (`REGISTRY`), then remove only its own names.
- A body value: `Int` and `Year` may be a JSON integer; `Bool` a JSON boolean; `Object` and `List` pass as they are; other types are JSON text. An explicit `null` counts as absent.
- The clock is in the table `app_setting`, key `demo_now`, as ISO text with a UTC offset. `open_session` reads it with a short extra connection before `open_runtime`.
- Test fixtures (`tests/api/conftest.py`): `db_path`, `api` (`get(path, user=None, **query)`, `post(path, body=None, user=None)`), `user_with(role)`.

Operations (all below `/api/v1`):

| Operation | Result |
| --- | --- |
| `system.health` | `{"status": "ok"}` |
| `system.about` | `{"institution_name", "now", "clock_is_fixed"}` |
| `system.operations` | `{"items": [{"name", "method", "path", "roles", "public", "summary", "body"}]}` |
| `users.list` | `{"items": [{"user_id", "display_name", "roles"}]}` |
| `users.get` | `{"user_id", "display_name", "roles"}`; 404 when absent |
| `clock.set` | `{"now", "clock_is_fixed"}`; body `now`, `advance_days`, `clear` (exactly one) |

## Resume notes

(none)
