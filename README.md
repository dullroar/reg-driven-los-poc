# reg-driven-los-poc

A proof of concept of a loan origination system (LOS) for a Farm Credit System direct lender. The requirements come from regulations, not from interviews: one specification lists what each regulation requires, and the data model, the rules, the deadlines, the notices and the screens follow from it.

The purpose is to teach. A reader can follow one sentence of a regulation to a requirement, to a data attribute, to a rule, to a test and to a screen.

**Nothing here is legal advice.** No lawyer and no compliance officer reviewed the specification or the decisions that this project made in place of an institution.

## Status

The repository holds the specification, the tools, the checks and a work plan. The product is not built yet. The plan `plans/los-poc/` builds it in small steps that agents run: see [plans/los-poc/plan.md](./plans/los-poc/plan.md).

## What the product will be

- Python 3.12, managed with `uv`.
- A web application with server-rendered HTML (FastAPI and Jinja2): plain forms and tables, no JavaScript build, no desktop shell.
- A JSON API over HTTP that can do each thing that the screens can do. The product runs with no screens ("headless"), and a check proves that the screens use only the API operations.
- SQLite. The catalog, the parameters and the demonstration scenarios load from CSV files in `data/`.
- Each rule, deadline, gate, notice and control names the specification ID that it carries out, and has a test that names the same ID.

## Layout

| Path | Purpose |
| --- | --- |
| [AGENTS.md](./AGENTS.md) | Rules for agents. `CLAUDE.md` points to it. |
| [docs/](./docs/README.md) | Documents for humans. The specification is in [docs/spec/](./docs/spec/regulation-driven-loan-origination-requirements.md). |
| [memory/](./memory/AGENTS.md) | Facts for agents. One file for each fact. |
| [plans/](./plans/AGENTS.md) | Work plans, run by agents. |
| [scripts/](./scripts/AGENTS.md) | Scripts for agents and CI. |
| `src/los/`, `tests/` | The product and its tests. |
| `tools/` | Tools for the operator and the plan driver. |
| `data/` | Reference data and demonstration scenarios, as CSV. |

## Checks

```bash
python3 scripts/dev.py check       # lint and all tests (needs uv)
python3 scripts/check_context.py   # the repository controls
python3 scripts/spec_sync.py check # the specification is equal to its last copy to or from the gist
```

## License

MIT. See [LICENSE](./LICENSE).
