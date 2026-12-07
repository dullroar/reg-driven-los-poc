# reg-driven-los-poc

This is a proof of concept of a loan origination system (LOS) for a Farm Credit System direct lender. It is built from one specification that comes from the regulations: the data model, the rules, the deadlines, the notices and the screens follow from that specification. It is teaching material and a starting point for a team, not a product, and it is not legal advice.

**Nothing here is legal advice.** No lawyer and no compliance officer reviewed the specification or the decisions that this project made in place of an institution.

A reader can follow one sentence of a regulation to a requirement, to a data attribute, to a rule, to a test and to a screen. The [walkthrough](./docs/walkthrough/README.md) shows how.

## Quick start

You need Python 3.12 and [`uv`](https://docs.astral.sh/uv/). Run each command from the root of the repository.

```bash
uv sync                    # install the locked dependencies
uv run los init-db         # create the database file var/los.sqlite3 with its tables and views
uv run los load            # load the reference files and the ten demonstration scenarios
uv run los serve           # serve the screens and the API
```

Then open <http://127.0.0.1:8000>. On the sign-in page, choose a user. There is no password: the users are demonstration users. To start, choose **Olivia Oakridge** (loan officer). The ten scenarios are in the list of applications. [The demonstration script](./docs/demo-script.md) gives a 20-minute tour.

Use `--db`, `--host` and `--port` to change the database file, the address and the port. `uv run los load --reset` deletes the database file and loads it again.

In this repository, agents run every tool through `python3 scripts/dev.py`, for example `python3 scripts/dev.py los serve`. It calls `uv` with the locked dependencies.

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

[docs/api.md](./docs/api.md) lists each operation, how values travel and what the errors mean. [examples/](./examples/README.md) has a small client.

## Tests and checks

```bash
python3 scripts/dev.py check       # lint and all tests (needs uv)
python3 scripts/dev.py test tests/rules   # the tests of one folder
python3 scripts/check_context.py   # the repository controls
python3 scripts/trace.py coverage  # which specification IDs have code and tests
python3 scripts/spec_sync.py check # the specification is equal to its last copy to or from the gist
python3 test-cases/run.py          # the system test: whole loan files through the API (see test-cases/README.md)
```

## Map of the repository

| Path | What it holds |
| --- | --- |
| [docs/](./docs/README.md) | Documents for humans. The specification is in [docs/spec/](./docs/spec/regulation-driven-loan-origination-requirements.md). |
| `src/los/` | The product, in layers. `operations/` is the one way in. `api/` and `web/` are clients of it. |
| `tests/` | The tests. Each test that proves a specification ID names it. |
| `data/reference/` | The catalog, the parameters, the calendars and the rule tables, as CSV. |
| `data/seed/` | The demonstration scenarios, as CSV. |
| `examples/` | A client that uses the API only. |
| [test-cases/](./test-cases/README.md) | The system test: the test plan, the test cases, synthetic loan files and the result of each test run. |
| `scripts/` | Scripts for agents and CI. |
| `tools/` | Tools for the operator and the plan driver. |
| [AGENTS.md](./AGENTS.md) | Rules for agents. `CLAUDE.md` points to it. |
| `memory/` | Facts for agents. One file for each fact. |
| The folder `plans` | Work plans that agents run. |

## Where to read next

1. [docs/walkthrough/README.md](./docs/walkthrough/README.md): seven pages, from a regulation to working code.
2. [docs/architecture.md](./docs/architecture.md): the layers, the fact pattern and the request path of one act.
3. [docs/demo-script.md](./docs/demo-script.md): a 20-minute demonstration.
4. [docs/extending.md](./docs/extending.md): what to replace to build a real system, and recipes to extend this one.
5. [docs/traceability.md](./docs/traceability.md): each specification ID with its code and its tests.

## License

MIT. See [LICENSE](./LICENSE).
