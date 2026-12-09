---
id: g01-openapi
status: done
depends_on: [t03-screen-helpers, a01-setup]
touches:
  - src/los/api/app.py
  - src/los/api/openapi.py
  - src/los/web/app.py
  - src/los/web/routes/api_docs.py
  - src/los/web/templates/api_docs
  - scripts/gen_api_docs.py
  - docs/openapi.json
  - docs/api.md
  - tests/api/test_openapi.py
  - tests/tools/test_gen_api_docs.py
  - tests/web/test_api_docs.py
  - memory/api-documents-stay-current.md
  - memory/AGENTS.md
  - data/reference/system_tables.d/g01-openapi.csv
  - tests/api/operation_roles.d/g01-openapi.csv
lane: scripts
gate: python3 scripts/dev.py test tests/api tests/tools tests/web && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && test -s memory/api-documents-stay-current.md && python3 scripts/check_api_parity.py --docs && python3 scripts/check_docs.py reader && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T23:16:24Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Give each operation a full OpenAPI description, and serve Swagger with no file from another host

## The finding (F-24, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-24. The OpenAPI document lists each operation, but it has no schema of a request body, of an answer or of an error. `los serve` gives no OpenAPI document. The Swagger page is off, because it loads scripts from another host.

## Read first

- `docs/api.md`: how values travel, the results and the errors.
- `src/los/api/app.py`, `src/los/operations/registry.py` (the class `Operation`: name, method, path, summary, roles, public, body with type names such as `Code`, `Date?`, `Object`), `src/los/types.py` (the type names).
- `src/los/web/app.py` (it makes the application with `openapi_url=None`).
- `src/los/web/static/vendor/swagger-ui/` (step `a01-setup` put the files there).
- `scripts/check_api_parity.py`: the command `table` and the option `--docs`.

## Change

- Write the tests first.
- Write `src/los/api/openapi.py`: a function that makes the OpenAPI document from the registry. For each operation:
  - a tag from the first part of its name (`applications`, `decisions`);
  - the summary, and a description that names the roles in words;
  - an extension `x-los-roles` with the role codes, and `x-los-public`;
  - each path parameter;
  - for a `POST`, the schema of the body from the type names: `Money`, `Rate` and `Ratio` are text with a pattern; `Date` and `Timestamp` are text with a format; `Tri` is one of `Y`, `N`, `Unknown`; `Code` is text; `Int` and `Bool` are their JSON types; a `?` makes the field optional; `Object` and `List` are open;
  - the answers: 200 with an open object, and each error of the table "Results and errors" of `docs/api.md` that the operation can give, with one shared schema of the error body;
  - the security scheme: the header `X-LOS-User`, with the sentence that it is a claim and not authentication.
- Serve the document at `/api/v1/openapi.json` from `los serve` and from `los serve-api`.
- Serve the Swagger page at `/api/docs` from both, with the files of `src/los/web/static/vendor/swagger-ui/` only. A test reads the page and fails when it names a host other than its own. The page lets a reader set the header `X-LOS-User`.
- Write `scripts/gen_api_docs.py` (run it with `python3 scripts/dev.py run -- python scripts/gen_api_docs.py`): it writes `docs/openapi.json` (sorted keys, two spaces) and the table of operations in `docs/api.md`, between two marker comments. With `--check` it writes nothing and fails when a file is stale. Put the markers around the table that exists. The lines of the table stay equal to what `python3 scripts/check_api_parity.py table` prints, so that `--docs` still passes.
- Change the text of `docs/api.md` that says that the interactive pages are off. Say where the Swagger page is, how to choose the acting user, and that `docs/openapi.json` is the same document as a file.
- An answer has an open schema, because an operation does not declare the form of its result. Say that limit in `docs/api.md`.
- **Complete.** A test reads the registry and fails when one operation is not in the document, or when an operation has no summary, no description, no tag, no role text, a path parameter with no description, a body field with no schema, or no error answer. Each `POST` operation with body fields has one example of the body, with values in the form that `docs/api.md` gives. The description uses the docstring of the operation function when it has one.
- **Current.** Add to `docs/api.md` a short part "Keep these documents current": after a change to an operation (a new one, a path, a role, a body field, a summary), run `python3 scripts/dev.py run -- python scripts/gen_api_docs.py` and commit `docs/openapi.json` and `docs/api.md` with the change. The served document comes from the registry, thus it is always current. The two files are copies, and the option `--check` finds a stale copy.
- Write the memory `memory/api-documents-stay-current.md` for the agents that come after this plan. The gist: "Read me when: you add or change an operation, its path, its roles, its body fields or its summary." The text: the three places (the served document, `docs/openapi.json`, the table in `docs/api.md`); the one command that makes the two files; the check command; the rule that a plan step changes the two files only when it names them in `touches`, and that the last step of that plan makes them current if not. Then run `python3 scripts/build_indexes.py`, which writes `memory/AGENTS.md`.

## Do not change

- The path, the method or the roles of an operation. `docs/README.md`. Files outside `touches`. The `gate` command.

## Done when

- The OpenAPI document has each operation of the registry, a body schema and a body example for each `POST` operation that has body fields, and the error answers of each operation.
- The memory exists and `memory/AGENTS.md` lists it.
- `/api/docs` opens with no request to another host.
- The gate passes.

## Record

2026-12-07. The work of the step is complete. The gate passes.

| Part of the gate | Result |
| --- | --- |
| `dev.py test tests/api tests/tools tests/web` | pass (811 tests) |
| `gen_api_docs.py --check` | pass |
| `test -s memory/api-documents-stay-current.md` | pass |
| `check_api_parity.py --docs` | pass (0 problems) |
| `check_docs.py reader` | pass (0 problems) |
| `check_context.py` | pass |
| `dev.py check` | pass (2429 tests) |

After the merge of the plan branch, `applications.list` reads a new query value, `number`. A test of this step found it. This step added it to `QUERY` and made `docs/openapi.json` again.

Decisions for later steps:

- `src/los/api/openapi.py` makes the document. It holds the tables `QUERY`, `EXAMPLES` and `PATH_PARAMETERS`. The memory `api-documents-stay-current` says when to add a row.
- The errors of an operation come from its form (method, roles, path, body) and from the errors that its docstring names. They are not proved by a call of each error.
- Each operation also has a 500 answer with no body schema. Some public operations have no other error.
- The Swagger page is one static file, `src/los/web/templates/api_docs/page.html`. Both servers give it. The API layer reads the file and does not import `los.web`.
- `scripts/AGENTS.md` is not in `touches`. `scripts/build_indexes.py` changed it because of the new script, as `plan.md` ("Parallelism") says.
- No person or tool opened the Swagger page in a browser. The tests read the HTML and load each file that it names.

## Resume notes

None now. The orchestrator decision below removed the block, and the gate passes. The text that follows is the history.

Blocked on one part of the gate: `python3 scripts/check_docs.py reader`. It reports:

1. `docs/README.md`: no line for `data-dictionary.md` (the file is from step `g02-data-dictionary`).
2. `docs/README.md`: no line for `glossary.md` (the file is from step `t01-terms`).
3. `docs/traceability.md`: 30 lines differ from `python3 scripts/trace.py matrix`.

This step did not change these two files, and the matrix names no file of this step. The step may not change them: `docs/README.md` is under "Do not change", and the two files are not in `touches`. `plan.md` says that generated documents wait for step `v02-sync-and-walk`.

Decision necessary (orchestrator): make the two documents current on the plan branch, or add them to `touches` of a step that may change them. Then run the gate again. No other work remains in this step.

### Orchestrator decision, 2026-12-07 (after attempt 1)

Attempt 2 was stopped by the orchestrator before it did work. The orchestrator made `docs/README.md` and `docs/traceability.md` current on the plan branch (an interim sync), and this worktree has that merge. `python3 scripts/check_docs.py reader` passed on the plan head. Run the gate again. If the matrix still differs because of a file of this step, write it here and stop: do not change the two documents.
