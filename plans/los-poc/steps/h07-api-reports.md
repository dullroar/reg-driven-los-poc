---
id: h07-api-reports
status: done
depends_on: [h01-api-core, c14-reports, c15-retention, c17-services-review]
touches:
  - src/los/operations/monitoring.py
  - src/los/operations/hmda.py
  - src/los/operations/reports.py
  - tests/api/test_monitoring.py
  - tests/api/test_reports.py
  - docs/spec/issues/h07-api-reports-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_monitoring.py tests/api/test_reports.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require monitoring.should_request monitoring.get monitoring.record monitoring.access_log hmda.quarter hmda.document_exclusion hmda.lock reports.ybs reports.overrides reports.lineage reports.retention reports.board reports.receive_batch
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:39:01Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the operations for restricted data and the regulatory reports

The operations of the compliance officer. The API must keep monitoring information as far from the credit decision as the screens do: a client that is not the compliance role gets nothing, and the attempt is on the log.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.8, 9, 10 (IC-1 to IC-7) and 12; rule MI-2; test AT-22.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `monitoring.should_request` | GET | `/applications/{application_id}/monitoring/request` | any user | `should_request`: must the lender ask for monitoring information, and on what basis. No restricted value. |
| `monitoring.get` | GET | `/applications/{application_id}/monitoring` | any user | The monitoring information, through `los.monitoring.read`. The store decides: a role other than compliance gets 403 `restricted`, and the store logs the attempt. |
| `monitoring.record` | POST | `/applications/{application_id}/monitoring` | any user | `los.monitoring.record` for one party. The store decides who can. |
| `monitoring.access_log` | GET | `/applications/{application_id}/monitoring/access-log` | compliance | `access_log_of`: each read and each refused attempt. |
| `hmda.quarter` | GET | `/reports/hmda/{quarter}` | compliance | `build_quarter`: the register rows of a quarter (`2027Q1`), the validation problems and the lock state. |
| `hmda.document_exclusion` | POST | `/reports/hmda/{quarter}/exclusions` | compliance | Document why an application is not on the register. |
| `hmda.lock` | POST | `/reports/hmda/{quarter}/lock` | compliance | `lock_quarter`. Gate G-08 can block. |
| `reports.ybs` | GET | `/reports/ybs` | any user | The young, beginning and small farmer report. |
| `reports.overrides` | GET | `/reports/overrides-and-exceptions` | any user | Each override of a determination and each underwriting exception. |
| `reports.lineage` | GET | `/lineage/{determination_id}` | any user | From a determination back to each fact, with its source and document. |
| `reports.retention` | GET | `/reports/retention` | any user | The records that can be disposed of. Nothing is deleted. |
| `reports.board` | GET | `/reports/board` | any user | The board report of `los.reports.board`. |
| `reports.receive_batch` | POST | `/interfaces/batches/{batch_id}` | administrator | `receive_batch`: the interface batch control (records with a count and a control total). |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- The three `monitoring` operations that touch values name no role in `@operation`. They give `call.user["roles"]` to the store, and the store refuses and writes the access log. A role check in the operation would stop the call before the log (MI-2).
- `hmda.quarter` gives the roles of the user to `build_quarter` in the same way.
- Tests: acceptance test AT-22 by the API: an underwriter calls `monitoring.get`, gets 403 `restricted` and no value in the body, and `monitoring.access_log` (as compliance) has the refused attempt; a compliance user gets the values and the log grows by one; `monitoring.record` when `should_request` is false is refused; the HMDA quarter of the seeded data has rows and `hmda.lock` with open problems is 409 `gate_blocked`; a loan officer gets 403 `role` on `hmda.quarter`; the lineage of a determination reaches a fact with its source; the retention report deletes nothing (count the rows before and after); a batch whose control total is wrong is refused. Use `pytest.mark.operation`, not an `AT-` mark.
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- An attempt to read restricted data through the API is refused and logged, like an attempt through a screen.
- The gate passes.

## Record

Gate: the `gate` command above. Result on 2026-12-04: pass (23 API tests, 1432 tests in `check`, parity 0 problems).

Files: `src/los/operations/monitoring.py`, `hmda.py`, `reports.py`; `tests/api/test_monitoring.py`, `test_reports.py`.
The shape of each result is in the docstring of its handler. Decisions:

- `monitoring.get` needs the query `party_id`. `monitoring.record` has the body `party_id` and `values`. It does not return the values.
- `hmda.quarter` builds an open quarter again. A locked quarter returns the stored rows. Result: `quarter`, `locked`, `rows`, `problems`.
- `hmda.lock` raises `GateBlocked` (409 `gate_blocked`) when G-08 fails.
- `reports.ybs`, `reports.overrides` and `reports.board` need the queries `period_start` and `period_end` (dates).
- `reports.overrides` leaves out compensating controls. `reports.board` has them.
- `reports.retention` uses the clock date. `reports.lineage` returns the `Lineage` of `los.reports.lineage`.
- `reports.receive_batch`: body `records` and optional `amount_field`. A mismatch sets the batch `held` and gives 403 `control`.
- No operation builds a batch. A test inserts the batch row directly.

## Resume notes

(none)
