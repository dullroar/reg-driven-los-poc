---
id: a10-runtime
status: done
depends_on: [a06-loader, a07-params, a08-calendars]
touches:
  - src/los/runtime.py
  - tests/test_runtime.py
  - tests/conftest.py
lane: none
gate: python3 scripts/dev.py check
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:49:04Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the runtime object and the plug-in discovery

Every process function and every service takes one argument that carries what it needs: the connection, the catalog, the clock, the fact store, the parameters and the calendars. This step writes that object, and the discovery that lets later steps add event handlers, gates and start-up hooks with no edit to a shared file.

## Read first

- `plans/los-poc/architecture.md`: sections 3, 11 (the last item) and 14.

## Change

- `src/los/runtime.py`: the dataclass `Runtime` with the fields `conn`, `catalog`, `clock`, `store` (a `FactStore`), `params` (a `Params`), `calendars` (a `Calendars`), `reference_dir`.
- `open_runtime(db_path=None, *, clock=None, reference_dir=None) -> Runtime`: connect, load the catalog, build the parts, run the discovery once, then call each start-up hook with the runtime. `close_runtime(rt)`.
- `on_startup(function)`: a decorator that adds a function `(rt) -> None` to the list `STARTUP`. A later step uses it to add a listener to `rt.store.listeners`.
- `discover()`: import every module of the package `los` with `pkgutil.walk_packages`, except `los.web`, `los.api` and `los.commands` and their sub-modules (the operations in `los.operations` are found, so that each `@operation` registers). Run it only once for each process. An import error in one module must stop the program with the module name in the message; do not hide it.
- `runtime_for(conn, catalog, clock, reference_dir)`: the same parts over an open connection. `open_runtime` uses it.
- `tests/conftest.py`: add the fixture `rt`: a runtime over a new in-memory database with `init_db` and `load_reference` applied (the real reference files) and the `clock` fixture (2027-03-01T09:00). Add the fixture `seeded_rt`: the same with `load_seed` of `data/seed/`. Every later step uses these two fixtures. Keep the fixtures that are already in the file.
- Tests: `open_runtime` on a temporary database that `init_db` and `load_reference` filled; a start-up hook runs once; `discover` imports a module that the test adds to a temporary package path (or prove it with `los.rules`).

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a05-facts: `FactStore`.
- a06-loader: `load_reference`.
- a07-params: `Params`.
- a08-calendars: `Calendars.from_reference`.

## Done when

- `open_runtime` works on a database made by `los init-db` and `los load`.
- The gate passes.

## Record

Gate `python3 scripts/dev.py check`: 275 passed, 2026-12-04.

- `los.runtime`: `Runtime`, `open_runtime`, `close_runtime`, `runtime_for(conn, catalog, clock, reference_dir)`, `on_startup`, `STARTUP`, `discover`.
- Discovery skips `los.web`, `los.api`, `los.commands`. An import error raises `RuntimeError` with the module name.
- Fixtures `rt` and `seeded_rt` in `tests/conftest.py`. `rt` also runs `load_parameters`, so `rt.params` has data.
- `open_runtime` does not run `init_db` or load data: the database must exist already.

## Resume notes

(none)
