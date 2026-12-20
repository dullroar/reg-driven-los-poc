# Getting started

Use synthetic data only. This demonstration has no production authentication. A reset deletes the selected demonstration database and cannot be undone.

## Try it with Docker

You need Docker. You do not need Python. [Run the demonstration with Docker](./docs/run-with-docker.md) gives each step: get the folder `launch`, start the launcher, and choose your job role on the start page.

The launcher gets a published image. If the image is not published yet, build it from this repository. The last part of that page shows how.

## Quick start

You need Python 3.12 and [`uv`](https://docs.astral.sh/uv/). Run each command from the root of the repository.

```bash
uv sync                    # install the locked dependencies
uv run los demo            # make the demonstration database and serve the screens and the API
```

Then open the start page at <http://127.0.0.1:8000/start>. Choose your job role. There is no password: the users are demonstration users. The demonstration date is 2027-03-03.

`uv run los demo` makes the database `var/demo.sqlite3` the first time and keeps your work after that. `uv run los demo --reset` makes it again. [The demonstration tour](./docs/demo-script.md) takes 20 minutes. The [job aids](./docs/job-aids/README.md) tell a person in each role what to do. [The sample loan](./SAMPLE_LOAN.md) is the example application, `A-2026-0002`, with its screens in each job role.

To run the steps one at a time, use these commands. They use the database `var/los.sqlite3`.

```bash
uv run los init-db         # create the database with its tables and views
uv run los load            # load the reference data and the ten demonstration scenarios
uv run los demo-data       # optional: add the demonstration applications
uv run los serve           # serve the screens and the API
```

Use `--db`, `--host` and `--port` to change the database, the address and the port. `uv run los load --reset` deletes the database and loads it again.

In this repository, agents run every tool through `python3 scripts/dev.py`, for example `python3 scripts/dev.py los demo`. It calls `uv` with the locked dependencies.

## Use with no screens

The product works with no screens. Each thing that the screens can do is also an API call.

```bash
uv run los serve-api       # serve the HTTP API alone, on http://127.0.0.1:8000/api/v1
```

Call one operation with `curl`. The header `X-LOS-User` names the acting user. It is a claim, not authentication.

```bash
curl -s http://127.0.0.1:8000/api/v1/applications -H 'X-LOS-User: u-officer'
```

Or call one operation with no server at all:

```bash
uv run los api call applications.list --user u-officer
```

With `los serve` or `los demo`, the Swagger page at <http://127.0.0.1:8000/api/docs> describes each operation. [docs/api.md](./docs/api.md) says how values travel and what the errors mean. [examples/](./examples/README.md) has a small client.

## Tests and checks

```bash
python3 scripts/dev.py check       # lint and all tests in parallel (needs uv)
python3 scripts/dev.py test tests/rules   # the tests of one folder
python3 scripts/check_context.py   # the repository controls
python3 scripts/trace.py coverage  # which specification IDs have code and tests
python3 scripts/spec_sync.py check # the specification is equal to its last copy to or from the gist
python3 test-cases/run.py          # the system test: whole loan files through the API (see test-cases/README.md)
```

`check` selects the number of test processes automatically. Set `LOS_TEST_PROCESSES` to a number to choose the count, or to `1` to run in one process. `test` uses the arguments that you give it.

## Paired independent review

Use a clean local Compliance checkout and its isolated Python environment with the same verified Foundation bundle. Set `RDD_REVIEW_ROOT` and `RDD_REVIEW_PYTHON` to absolute local paths in your shell; do not commit those values. The operator selects the local reviewer; the request cannot supply a path or role. See [paired assumptions and replay](docs/rdd-demo-assumptions.md) for the pinned revision and witness commands.

The review is explicitly requested. If the reviewer is not configured or cannot start, the LOS remains usable and the review is unavailable. It does not substitute sample output. The demo clock and the recorded event dates are distinct from the review instant. Inspect the scenario dates before interpreting a result.

To change a shared setting, make the approved change in Foundation, export a new verified bundle, and install that same bundle in both products. A local unmatched change is not a published release. Follow the Foundation and importer instructions; never rewrite historical determinations or booked snapshots. `python3 scripts/import_rdd.py --check` verifies the installed local release. `python3 scripts/project_rdd.py --check` checks the LOS projection.

For a disconnected review, check the paths, executability, matching bundle and current snapshot; then run the review again. The recorded diagnostics and [demo assumptions](docs/rdd-demo-assumptions.md) distinguish missing source evidence from a failed process. Do not paste loan data into logs. Remove the two reviewer variables to run without the paired reviewer.

## Map of the repository

| Path | What it holds |
| --- | --- |
| [docs/](./docs/README.md) | Documents for humans. The specification is in [docs/spec/](./docs/spec/regulation-driven-loan-origination-requirements.md). |
| [docs/job-aids/](./docs/job-aids/README.md) | One job aid for each job role and one for the other roles, with images and browser walks. |
| [docs/data-dictionary.md](./docs/data-dictionary.md) | Each table of the database: its columns, types, keys and meaning. |
| [docs/openapi.json](./docs/openapi.json) | The OpenAPI description of the API. The running product shows it at `/api/docs`. |
| `src/los/` | The product, in layers. `operations/` is the one way in. `api/` and `web/` are clients of it. |
| `tests/` | The tests. Each test that proves a specification ID names it. |
| `data/reference/` | The catalog, the parameters, the calendars and the rule tables, as CSV. |
| `data/seed/` | The demonstration scenarios, as CSV. |
| `data/demo/` | The demonstration applications, as lists of operation calls. |
| `launch/` | The launchers that start the demonstration with Docker. |
| `examples/` | A client that uses the API only. |
| [test-cases/](./test-cases/README.md) | The system test: the test plan, the test cases, synthetic loan files and the result of each test run. |
| `scripts/` | Scripts for agents and CI. |
| `tools/` | Tools for the operator and the plan driver. |
| [AGENTS.md](./AGENTS.md) | Rules for agents. `CLAUDE.md` points to it. |
| `memory/` | Facts for agents. One file for each fact. |
| The folder `plans` | Work plans that agents run. |

## Technical reading list

1. [docs/walkthrough/README.md](./docs/walkthrough/README.md): seven pages, from a regulation to working code.
2. [docs/architecture.md](./docs/architecture.md): the layers, the fact pattern and the request path of one act.
3. [docs/extending.md](./docs/extending.md): what to replace to build a real system, and recipes to extend this one.
4. [docs/traceability.md](./docs/traceability.md): each specification ID with its code and its tests.
5. [docs/api.md](./docs/api.md): how values travel and what the errors mean.
