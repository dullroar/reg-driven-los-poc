---
id: h03-demo-command
status: pending
depends_on: [g04-demo-portfolio-compliance, h01-start-page]
touches:
  - src/los/commands/demo.py
  - tests/test_demo_command.py
  - data/reference/system_tables.d/h03-demo-command.csv
  - tests/api/operation_roles.d/h03-demo-command.csv
lane: none
gate: python3 scripts/dev.py test tests/test_demo_command.py tests/test_cli.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add one command that makes the demonstration database and serves the product

## Why

To see the product, a person runs four commands today, then sets the clock by hand. The container and the job aid walks need one command that does all of it.

## Read first

- `src/los/commands/init_db.py`, `load.py`, `demo_data.py`, `serve.py`: the parts that exist.
- `src/los/web/deps.py`: the session key comes from the environment variable `LOS_SESSION_KEY`, or is new at each start (finding F-23).
- `plans/role-pilot/reference/decisions.md`, D-6 and D-7.

## Change

- Write the tests first.
- Add the command `los demo` with the options `--db` (default: the value of `LOS_DB`, or `var/demo.sqlite3`), `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reset`, and `--prepare-only`.
- When the database file does not exist, or with `--reset`: make the database, load the reference data and the seed, run the demonstration portfolio. When the file exists, change no data.
- Keep the session key in a file beside the database, with the name of the database and the end `.key`. Make it at the first start, with a file mode that only the owner reads. Set `LOS_SESSION_KEY` from it before the application starts. Thus a restart does not sign the users out. Never print the key.
- Print the address of the start page: `Open http://<host>:<port>/start`.
- `--prepare-only` does all but the serve, and ends with the exit code 0. The tests and the image build use it.
- Call the functions of the other command modules. Do not copy their code.

## Do not change

- The commands that exist. Files outside `touches`. The `gate` command.

## Done when

- `python3 scripts/dev.py los demo --db var/t.sqlite3 --prepare-only` makes a database with the 18 applications of the portfolio and the seed applications.
- A second run changes nothing and keeps the key file.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
