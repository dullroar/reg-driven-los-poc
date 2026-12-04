---
id: d01-web-shell
status: pending
depends_on: [a10-runtime]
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
  - src/los/db/schema/60_web.sql
  - tests/web/conftest.py
  - tests/web/test_shell.py
  - docs/spec/issues/d01-web-shell-*.md
lane: none
gate: python3 scripts/dev.py test tests/web/test_shell.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the web application shell: app, sign-in, layout, style sheet

The user interface is a web application that the server renders: a form and a table for each thing, like the green screens that loan systems grew from, with a modern and calm look. This step writes the frame that the other screen steps fill.

## Read first

- `data/seed/00-institution/users.csv`.
- `plans/los-poc/architecture.md`: sections 12 and 13.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- Follow architecture section 13: pages rendered on the server, plain HTML forms, post then redirect, no JavaScript framework and no build step. A route calls services and process functions; it holds no rule and no SQL.
- `src/los/web/app.py`: `create_app(db_path=None, reference_dir=None) -> FastAPI`. It includes the `router` of each module in `src/los/web/routes/` (found with `pkgutil`), mounts `/static`, and builds the navigation from the `NAV` lists of the route modules (`NAV = [("Label", "/path", roles)]`, where an empty `roles` means everybody).
- `src/los/web/deps.py`: FastAPI dependencies: `get_rt` (opens a runtime for the request and closes it after), `current_user` (reads the user ID from a signed cookie and loads the `app_user` row; redirects to `/sign-in` when absent), `require_role(*roles)`, `render(request, template, **context)` (adds the user, the navigation, the demonstration date and flash messages). Sign the cookie with `hmac` and a key from the environment variable `LOS_SESSION_KEY`; when the variable is absent, make a random key at start with `secrets.token_hex`. Never write a key in the code.
- The demonstration clock: `src/los/db/schema/60_web.sql` has a table `app_setting` (`key`, `value`). When the key `demo_now` exists, `get_rt` builds the runtime with a `FixedClock` at that time; else the default clock. Show the date of the clock in the header of every page, with the words `demonstration date` when it is fixed.
- `src/los/web/routes/home.py`: `/sign-in` (GET: the list of demonstration users with their roles; POST: set the cookie), `/sign-out`, `/` (the work list: applications with status, the next legal deadline and the count of open tasks; an empty list when no application module is there yet: read the tables through a small query function in this module), `/healthz`.
- There is no real authentication. Say so on the sign-in page in one sentence.
- `base.html`: a header with the institution name (parameter `institution_name`), the navigation, the user and role, the demonstration date; blocks `title`, `extra_css`, `content`; a footer line: `Proof of concept. Not legal advice. Demonstration data only.`
- `los.css`: one hand-written file, no framework. System fonts; numbers in tables in a monospaced font with tabular figures; a narrow accent color; dense tables with clear row lines; forms as label-and-field grids; status badges (`.badge-m` for a legal deadline, `.badge-o` for an internal warning, `.badge-block` for a blocker, `.badge-ok`); a visible focus outline; colors for light and dark from `prefers-color-scheme`; a print style that hides the navigation. Every page must be usable with the keyboard only.
- `src/los/commands/serve.py`: `los serve [--db PATH] [--host 127.0.0.1] [--port 8000]` runs uvicorn. The default host is the loopback address.
- `tests/web/conftest.py`: the fixture `client`: a `TestClient` over a temporary database file with `init_db`, `load_reference` and `load_seed`, and the helper `sign_in(client, user_id)`. `tests/web/test_shell.py`: the sign-in redirect; sign in and see the work list; a tampered cookie is refused; `require_role` gives 403; `/healthz`; the static file is served.

## Do not change

- `src/los/web/app.py`, `base.html` and `los.css` (unless this step owns them).
- Everything outside `src/los/web/` and `tests/web/`.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- `python3 scripts/dev.py los serve --help` works. Do not start a server in the gate.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
