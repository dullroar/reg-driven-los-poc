---
id: d01-web-shell
status: done
depends_on: [h01-api-core]
touches:
  - src/los/web/__init__.py
  - src/los/web/app.py
  - src/los/web/deps.py
  - src/los/web/routes/__init__.py
  - src/los/web/routes/home.py
  - src/los/web/templates/base.html
  - src/los/web/templates/home/*
  - src/los/web/static/los.css
  - src/los/commands/serve.py
  - tests/web/conftest.py
  - tests/web/test_shell.py
  - src/los/operations/extra_d01.py
  - tests/api/test_extra_d01.py
  - docs/spec/issues/d01-web-shell-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_shell.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T19:02:36Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the web application shell: app, sign-in, layout, style sheet

The user interface is a web application that the server renders: a form and a table for each thing, like the green screens that loan systems grew from, with a modern and calm look. It is one client of the operations; the HTTP API is another. This step writes the frame that the other screen steps fill.

## Read first

- The step files `plans/los-poc/steps/h01-api-core.md`: the operations that this step calls. Their `Record` sections give the shape of each result. `python3 scripts/dev.py los api list` prints all operations.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13.3: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route reaches the product only through operations: `operate(request, "area.verb", path=..., query=..., body=...)`, with the name as plain text. A module in `src/los/web/` imports from the package `los` only `los.operations`, `los.api` and `los.web`; `python3 scripts/check_api_parity.py` is in the gate and refuses any other import.
- `src/los/web/app.py`: `create_app(db_path=None, reference_dir=None) -> FastAPI`. It includes the `router` of each module in `src/los/web/routes/` (found with `pkgutil`), mounts `/static`, includes `api_router(db_path, reference_dir)` of `los.api.app` (so one server gives the screens and the API), and builds the navigation from the `NAV` lists of the route modules (`NAV = [("Label", "/path", roles)]`, where an empty `roles` means everybody).
- `src/los/web/deps.py`: FastAPI dependencies: `get_session` (opens `los.operations.open_session` for the request and closes it after); `current_user` (reads the user ID from a signed cookie and loads the user with the operation `users.get`; redirects to `/sign-in` when absent); `require_role(*roles)`; `operate(request, name, *, path=None, query=None, body=None) -> Outcome` (calls `los.operations.call_operation` with the session and the signed-in user; put `# check_api_parity: ignore (the shared helper)` on the line of that call, because the name is a variable there and only there); `render(request, template, **context)` (adds the user, the navigation, the result of `system.about` and flash messages). Sign the cookie with `hmac` and a key from the environment variable `LOS_SESSION_KEY`; when the variable is absent, make a random key at start with `secrets.token_hex`. Never write a key in the code.
- Show the date of the clock (from `system.about`) in the header of every page, with the words `demonstration date` when the clock is fixed.
- `src/los/web/routes/home.py`: `/sign-in` (GET: the list of demonstration users with their roles, from `users.list`; POST: check the user with `users.get`, then set the cookie), `/sign-out`, `/` (a landing page: the user, the roles, and the navigation entries as a list of links with one line of text each), `/healthz` (the result of `system.health`).
- There is no real authentication. Say so on the sign-in page in one sentence.
- `base.html`: a header with the institution name (from `system.about`), the navigation, the user and role, the demonstration date; blocks `title`, `extra_css`, `content`; a footer line: `Proof of concept. Not legal advice. Demonstration data only.`
- `los.css`: one hand-written file, no framework. System fonts; numbers in tables in a monospaced font with tabular figures; a narrow accent color; dense tables with clear row lines; forms as label-and-field grids; status badges (`.badge-m` for a legal deadline, `.badge-o` for an internal warning, `.badge-block` for a blocker, `.badge-ok`); a visible focus outline; colors for light and dark from `prefers-color-scheme`; a print style that hides the navigation. Every page must be usable with the keyboard only.
- `src/los/commands/serve.py`: `los serve [--db PATH] [--host 127.0.0.1] [--port 8000]` runs uvicorn on `create_app`: the screens and the API. The default host is the loopback address. (`los serve-api` of step h01 serves the API alone.)
- `tests/web/conftest.py`: the fixture `client`: a `TestClient` over a temporary database file with `init_db`, `load_reference` and `load_seed`, and the helper `sign_in(client, user_id)`. `tests/web/test_shell.py`: the sign-in redirect; sign in and see the landing page; a tampered cookie is refused; `require_role` gives 403; `/healthz`; the static file is served; the same application answers `GET /api/v1/health`.
- When an outcome is not `ok`, show the same page with `error.message`, each message of `error.fields` at its field, and `error.blockers` as a list with the specification ID of each blocker. Never show a stack trace.
- If a page needs data or an act that no operation gives, do not go around the rule. Add the operation in `src/los/operations/extra_d01.py` (thin, as architecture section 13.1 says) with an API test in `tests/api/test_extra_d01.py` that carries `pytest.mark.operation(...)`, and name it in the record. If the function below the operation is absent too, stop as blocked and say which one.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`, except the two `extra` files of this step.
- `scripts/check_api_parity.py`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/dev.py los serve --help` works. Do not start a server in the gate.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py test tests/web/test_shell.py && python3 scripts/dev.py check && python3 scripts/check_api_parity.py`. Result: pass (10 shell tests, 1178 in all, parity 0 problems), 2026-12-04.

Decisions for later screen steps:

- A route module exports `router` and `NAV = [("Label", "/path", roles, "one line of text")]`. The fourth item is optional.
- `los.web.deps`: `SessionDep`, `UserDep` (Annotated dependencies; ruff B008 forbids `Depends(...)` in defaults), `require_role(*roles)` (use as `Annotated[dict, Depends(require_role("x"))]`), `operate(request, name, ...)`, `render(request, template, status_code=200, **ctx)`, `redirect(url, flash=None)` (303, flash cookie shows once), `error_context(outcome)` (gives `message`, `fields`, `blockers`, `code`). Pass `error=error_context(outcome)` to `render` to show the error block of `base.html`.
- Routes are `async def` so that the session and the route run in one thread (sqlite). `operate` needs `SessionDep` or `UserDep` in the route.
- `tests/web/conftest.py`: fixtures `client` (no redirect following), `db_path`, `user_with(role)`; helper `sign_in(client, user_id)`.
- No extra operation was needed.

## Resume notes

(none)
