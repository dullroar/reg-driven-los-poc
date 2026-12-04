---
id: a02-foundation
status: done
depends_on: []
touches:
  - src/los/types.py
  - src/los/spec.py
  - src/los/clock.py
  - src/los/errors.py
  - src/los/cli.py
  - src/los/commands/__init__.py
  - tests/test_types.py
  - tests/test_spec.py
  - tests/test_clock.py
  - tests/test_cli.py
  - tests/test_smoke.py
lane: none
gate: python3 scripts/dev.py check
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:38:54Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the value types, the specification marker, the clock and the command frame

Layer 1 of the architecture: small modules with no dependency that every other module uses.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 0.3.
- `plans/los-poc/architecture.md`: sections 4, 5, 12 and 13 (the line about commands).
- `plans/los-poc/reference/spec.py`.

## Change

- `src/los/spec.py`: copy `plans/los-poc/reference/spec.py` byte for byte. Add `tests/test_spec.py`: the registry gets each ID, a second mark of the same function adds nothing, `implements()` with no ID raises.
- `src/los/types.py`: the types of architecture section 5. Public names: `money(text_or_decimal) -> Decimal`, `rate(...)`, `ratio(...)`, the `Tri` values `YES = "Y"`, `NO = "N"`, `UNKNOWN = "Unknown"`, `new_id() -> str`, `TYPE_NAMES`, `encode(value, type_name) -> str`, `decode(text, type_name)`. `decode(encode(x, t), t) == x` for each type. `money` rejects more than 2 places and rejects `float`. A `Timestamp` with no offset is an error. `Record` encodes as JSON with sorted keys and decimal values as text.
- `src/los/errors.py`: the error classes that a user action can cause, each with a message that a screen can show: `LosError` (the base), `FactError` (a value that the catalog refuses), `ControlError` (a control of specification section 10 refuses the action), `RestrictedError` (a read of restricted data), `WorkflowError` (a transition that the state diagram does not allow).
- `src/los/clock.py`: class `Clock` with `now() -> datetime` (with offset) and `today() -> date`. `SystemClock(zone)` reads the system time in the institution time zone (constant `INSTITUTION_ZONE = "America/Chicago"`). `FixedClock(start)` has `set(moment)` and `advance(days=0, hours=0)`. `default_clock()` returns a `FixedClock` when the environment variable `LOS_NOW` holds a timestamp, else a `SystemClock`.
- `src/los/cli.py`: keep `los --version`. Add subcommands by discovery: import each module of the package `los.commands` and call its `register(subparsers)`. A command module sets `handler` on its parser with `set_defaults`. With no command, print the help and return 0. `src/los/commands/__init__.py` holds only a docstring that explains the convention.
- Tests for each module. Use `pytest.mark.parametrize` for the encode and decode table. Keep `tests/test_smoke.py` passing; change it only if the help text changes.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Done when

- Each public function has type hints and a docstring that names the specification section.
- The gate passes.

## Record

Gate `python3 scripts/dev.py check`: passed on 2026-12-04 (151 tests).

Decisions for later steps:

- `los.types`: `money`, `rate`, `ratio`, `new_id`, `encode`, `decode`, `YES`, `NO`, `UNKNOWN`, `TRI_VALUES`, `TYPE_NAMES`. Each refuses `float` and `bool` and raises `FactError`. `rate` and `ratio` pad to 3 and 4 places and never round.
- `los.errors`: `LosError(message, *, spec_ids=())` has `.message` and `.spec_ids`. The subclasses are `FactError`, `ControlError`, `RestrictedError`, `WorkflowError`.
- `los.clock`: `Clock`, `SystemClock(zone)`, `FixedClock(start)` with `set` and `advance(days, hours)`, `default_clock()`, `INSTITUTION_ZONE`.
- `los.cli`: `build_parser()` and `main(argv)`. A command module in `los.commands` has `register(subparsers)` and sets `handler` (takes the parsed args, returns the exit code).

## Resume notes

(none)
