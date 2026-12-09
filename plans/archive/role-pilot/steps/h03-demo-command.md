---
id: h03-demo-command
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-08T06:52:16Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Add one command that makes the demonstration database and serves the product

## Why

To see the product, a person runs four commands today, then sets the clock by hand. The container and the job aid walks need one command that does all of it.

## Read first

- `src/los/commands/init_db.py`, `load.py`, `demo_data.py`, `serve.py`: the parts that exist.
- `src/los/web/deps.py`: the session key comes from the environment variable `LOS_SESSION_KEY`, or is new at each start (finding F-23).
- `plans/archive/role-pilot/reference/decisions.md`, D-6 and D-7.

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

Date: 2026-12-07 (the date of the session).

Gate: `python3 scripts/dev.py test tests/test_demo_command.py tests/test_cli.py && python3 scripts/dev.py check`. Result: passed. The two parts ran as two commands. The first part gave 17 passed. The second part gave 2900 passed, with the exit code 0. It took about 19 minutes.

Done when: `python3 scripts/dev.py los demo --db var/t.sqlite3 --prepare-only` made the database and the key file (mode 0600). A second run changed no data. `tests/test_demo_command.py` proves the count of the applications (the seed applications and 18 more).

Decisions that later steps need:

- The key file is `<database file name>.key`, for example `demo.sqlite3.key`. `--reset` keeps it.
- `--prepare-only` also makes the key file. Step `h04-container`: if the image build runs this command, delete the key file in the build. If not, each copy of the image has the same key. The first start of a container then makes a new key.
- The command builds the database in a temporary folder beside the target, then moves it. A build that stops leaves no part of a database. With `--reset`, a failed build keeps the old database.
- Do not run `--reset` while a server uses the database.
- The command always takes the session key from the file. It replaces a value of `LOS_SESSION_KEY` in the environment.
- The command prints the value of `--host`. With `--host 0.0.0.0` in a container, the launcher must give the tester the address `http://127.0.0.1:8000/start`.
- This step added no table and no operation, so it added no CSV file.

## Resume notes

(none)
