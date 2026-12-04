---
id: h08-api-admin
status: done
depends_on: [h01-api-core, c14-reports, c15-retention, c17-services-review]
touches:
  - src/los/operations/parameters.py
  - src/los/operations/jobs.py
  - src/los/operations/spec.py
  - tests/api/test_parameters.py
  - tests/api/test_spec_ops.py
  - docs/spec/issues/h08-api-admin-*.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_parameters.py tests/api/test_spec_ops.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py --require parameters.list parameters.history parameters.propose parameters.approve parameters.delegations jobs.run_daily spec.document spec.trace spec.trace_item spec.decisions
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:45:03Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the operations for parameters, the daily job, and the specification, traceability and decision pages

The operations of the administrator, and the operations that let a client walk from a requirement to the code that carries it out.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 1, 10 (IC-7) and 12.
- `scripts/trace.py` (the functions `spec_ids`, `markers`, `data_markers`): the operations show the same data; load the script as a module from its path, do not copy its logic.
- `src/los/operations/spec_text.py` (step h02): the helpers that read the specification text.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- `scripts/check_api_parity.py` (the docstring).
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.1. An operation is thin: read the call, call one service function or one process function with `by=call.user["user_id"]`, return the result. It holds no rule and no threshold. Give the name, the method, the path and each keyword of `@operation` as plain text: `scripts/check_api_parity.py` reads the source.
- The operations of this step:

| Operation | Method | Path (below `/api/v1`) | Roles | What it does |
| --- | --- | --- | --- | --- |
| `parameters.list` | GET | `/parameters` | any user | Each parameter: the value in force at the clock time, the mark, the source, the decision ID, and the changes that wait for approval. |
| `parameters.history` | GET | `/parameters/{name}` | any user | Each version of one parameter with its dates, who proposed and who approved. |
| `parameters.propose` | POST | `/parameters/{name}/changes` | administrator | `propose_change`: `new_value` (text in the form of the parameter type), `effective_from`. |
| `parameters.approve` | POST | `/parameter-changes/{change_id}/approve` | administrator | `approve_change`. The approver must be another user (IC-7): 403 `control`. |
| `parameters.delegations` | GET | `/delegations` | any user | The table of delegated authority. |
| `jobs.run_daily` | POST | `/jobs/daily` | administrator | `run_daily`: optional `today`. Returns the summary. |
| `spec.document` | GET | `/spec` | any user | The specification as Markdown text, and the list of its headings with anchors. |
| `spec.trace` | GET | `/trace` | any user | The traceability table: each ID with its title, its state, the code files and the test files. |
| `spec.trace_item` | GET | `/trace/{spec_id}` | any user | One ID: its text in the specification, the files that carry its marker with the lines around the marker, the data rows with that `spec_id`, the tests. |
| `spec.decisions` | GET | `/institution/decisions` | any user | The institution decisions of `docs/institution/decisions.csv` with their sources, and a first field `notice` that says they are working assumptions for a counsel to review. |

- Result shapes: a list is `{"items": [...]}`; a command that makes a thing returns its ID (`{"application_id": ...}`) and, where the state can change, the new `status`; a command on an existing thing returns the changed thing or `{"ok": true}`. Use the attribute names of the catalog as keys. Write the shape of each result in the docstring of its handler: the docstring is the contract for a client.
- `spec.document` and `spec.trace_item` return Markdown text, not HTML. A screen renders it; another client can show it as it is.
- The repository files that these operations read (`docs/spec/...`, `docs/institution/decisions.csv`, `scripts/trace.py`) are found from the root of the repository: the parent folders of the package. When a file is absent (an installed package with no repository), the operation answers 404 `not_found` with a clear message.
- Tests: a parameter change that one user proposes and approves is 403 `control`; with two administrators it takes effect on its date (set the clock with `clock.set` and read `parameters.list`); `jobs.run_daily` returns a summary and a loan officer gets 403; `spec.trace_item` of `AR-03` names `src/los/rules/ar03_reg_z_coverage.py`; `spec.document` has the heading of Part II; `spec.decisions` has the notice and one source link.
- Tests in `tests/api/`: call each operation over HTTP with the fixture `api` (the API application with no screens). Each test carries `pytest.mark.operation("<name>")` for the operations that it calls. Each command has a test of the success and a test of one refusal (a role, a gate, a control or a bad value) that asserts the status and `error.code`. Assert money as text (`"1250.00"`).
- If a function of an earlier step does not give what an operation needs, do not put the logic in the operation: stop as blocked and say which function is absent. A small read model (a SELECT that joins tables for a list) can be in the operation module, with the comment `# read model`.

## Do not change

- `src/los/operations/registry.py` and `src/los/api/` (unless this step owns them).
- The operation modules of other steps.
- Everything below the operations: rules, workflow, services, data. `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- From `spec.trace_item` a client can reach the rule text, the code path and the test path.
- The gate passes.

## Record

Gate: the step gate command. Result: passed (11 step tests, 1484 tests in `check`, parity 0 problems), 2026-12-04.

Modules: `parameters.py`, `jobs.py`, `spec.py` in `src/los/operations/`. The shape of each result is in the docstring of its handler.

- `parameters.list`: `{"items": [{parameter, scope, value, type, unit, effective_from, effective_to, mark, source, decision, parameter_version_id, approved_by, pending: [{change_id, new_value, effective_from, proposed_by, proposed_at}]}]}`.
- `parameters.history`: `{parameter, versions: [...], changes: [...]}`; 404 for an unknown name.
- `parameters.propose`: body `new_value` (Text), `effective_from` (Date); result `{change_id, status}`.
- `parameters.approve`: result `{change_id, status, parameter_version_id}`; 403 `control` for the proposer.
- `parameters.delegations`: `{"items": [...]}`; `max_exposure` is text.
- `jobs.run_daily`: `{today, missed, closed_incomplete, counteroffers_expired, escalations}`.
- `spec.document`: `{markdown, headings: [{level, title, anchor}]}`.
- `spec.trace`: `{"items": [{spec_id, kind, title, state, code, tests}]}`.
- `spec.trace_item`: `{spec_id, kind, title, state, text, code: [{file, markers: [{line, first_line, text}]}], data: [{file, row}], tests}`; 404 for an unknown ID.
- `spec.decisions`: `{notice, items: [{id, question, decision, value, unit, basis, confidence, review_needed, sources: [{name, url, accessed_on}]}]}`.

## Resume notes

(none)
