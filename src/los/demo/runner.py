"""Run the portfolio files against a database. Each step is one call of one operation."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from los.operations import call_operation, open_session
from los.types import fixed_ids

DEFAULT_PORTFOLIO = Path(__file__).resolve().parents[3] / "data" / "demo" / "portfolio"
# The demonstration date of decision D-6 of plan role-pilot.
DEMO_NOW = "2027-03-03T09:00:00-06:00"
CLOCK_USER = "u-admin"
STEP_KEYS = {"at", "user", "op", "path", "query", "body", "save", "expect"}
# The seed of the IDs of the portfolio. Each build gives the same IDs, so the screens and the notices are the same.
ID_SEED = "demonstration-portfolio"
# A name in braces. A JSON text inside a value starts with `{"`, so it does not match.
NAME = re.compile(r"\{([a-z][a-z0-9_]*)\}")


class PortfolioError(Exception):
    """A portfolio file is wrong, or an answer is not the one that a step expects."""


@dataclass
class Step:
    file: str
    number: int
    at: str
    user: str
    op: str
    path: dict[str, Any] = field(default_factory=dict)
    query: dict[str, Any] = field(default_factory=dict)
    body: dict[str, Any] = field(default_factory=dict)
    save: dict[str, str] = field(default_factory=dict)
    expect: dict[str, Any] = field(default_factory=dict)

    @property
    def where(self) -> str:
        return f"{self.file}, step {self.number} ({self.op} by {self.user} at {self.at})"


def load_portfolio(folder: str | Path = DEFAULT_PORTFOLIO) -> list[Step]:
    """Read each file of the folder. Return the steps in the order of the demonstration clock.

    Steps with the same time keep the order of the file names and then the order in the file.
    """
    files = sorted(Path(folder).glob("*.json"))
    if not files:
        raise PortfolioError(f"{folder}: there is no portfolio file")
    steps: list[Step] = []
    for path in files:
        steps += _read(path)
    return sorted(steps, key=lambda step: (datetime.fromisoformat(step.at), step.file, step.number))


def _read(path: Path) -> list[Step]:
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise PortfolioError(f"{path.name}: the file is not valid JSON: {error}") from error
    if not isinstance(items, list):
        raise PortfolioError(f"{path.name}: the file must be a list of steps")
    steps: list[Step] = []
    for number, item in enumerate(items, start=1):
        if not isinstance(item, dict) or not {"at", "user", "op"} <= set(item) <= STEP_KEYS:
            raise PortfolioError(f"{path.name}, step {number}: a step has `at`, `user`, `op` and only known keys")
        step = Step(path.stem, number, **item)
        if steps and datetime.fromisoformat(step.at) < datetime.fromisoformat(steps[-1].at):
            raise PortfolioError(f"{step.where}: the time is before the time of the step above")
        steps.append(step)
    return steps


def run_portfolio(db_path: str | Path, folder: str | Path = DEFAULT_PORTFOLIO) -> dict[str, dict[str, Any]]:
    """Run the portfolio on a database that `los load` made. Return the saved values of each file.

    Stop with `PortfolioError` at the first answer that is not expected.
    """
    steps = load_portfolio(folder)
    _refuse_a_second_portfolio(db_path, steps)
    saved: dict[str, dict[str, Any]] = {step.file: {} for step in steps}
    with fixed_ids(ID_SEED):
        for moment, group in _by_time(steps):
            _set_clock(db_path, moment)
            # A new session reads the new time of the clock.
            with open_session(db_path) as session:
                for step in group:
                    _run_step(session, step, saved[step.file])
        _set_clock(db_path, DEMO_NOW)
    return saved


def _by_time(steps: list[Step]) -> Iterator[tuple[str, list[Step]]]:
    group: list[Step] = []
    for step in steps:
        if group and step.at != group[0].at:
            yield group[0].at, group
            group = []
        group.append(step)
    if group:
        yield group[0].at, group


def _set_clock(db_path: str | Path, moment: str) -> None:
    with open_session(db_path) as session:
        outcome = call_operation(session, CLOCK_USER, "clock.set", body={"now": moment})
    if not outcome.ok:
        raise PortfolioError(f"the clock can not be set to {moment}: {json.dumps(outcome.data)}")


def _refuse_a_second_portfolio(db_path: str | Path, steps: list[Step]) -> None:
    """Refuse a database that holds one of the persons or businesses of the portfolio."""
    names = {step.body["party"]["legal_name"] for step in steps if step.body.get("party")}
    with open_session(db_path) as session:
        found = call_operation(session, CLOCK_USER, "parties.search", query={"q": ""})
    if not found.ok:
        raise PortfolioError(f"the database is not ready. Run `los load` first. {json.dumps(found.data)}")
    held = sorted(names & {item["legal_name"] for item in found.data["items"]})
    if held:
        raise PortfolioError(f"the database holds a portfolio already (for example {held[0]}). Load it again first.")


def _run_step(session: Any, step: Step, names: dict[str, Any]) -> None:
    outcome = call_operation(
        session,
        step.user,
        step.op,
        path=_fill(step.path, step, names),
        query=_fill(step.query, step, names),
        body=_fill(step.body, step, names, preserve_type=True),
    )
    wanted = step.expect.get("status", 200)
    if outcome.status != wanted:
        raise PortfolioError(f"{step.where}: expected {wanted}, got {outcome.status}: {json.dumps(outcome.data)}")
    for key, value in step.expect.get("answer", {}).items():
        got = _pick(outcome.data, key, step)
        if got != value:
            raise PortfolioError(f"{step.where}: expected `{key}` = {value!r}, got {got!r}: {json.dumps(outcome.data)}")
    for name, key in step.save.items():
        names[name] = _pick(outcome.data, key, step)


def _fill(value: Any, step: Step, names: dict[str, Any], *, preserve_type: bool = False) -> Any:
    """Put the saved values in the place of the names in braces."""
    if isinstance(value, dict):
        return {
            _fill(key, step, names): _fill(item, step, names, preserve_type=preserve_type)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_fill(item, step, names, preserve_type=preserve_type) for item in value]
    if not isinstance(value, str):
        return value
    whole = NAME.fullmatch(value)
    if whole and preserve_type:
        if whole[1] not in names:
            raise PortfolioError(f"{step.where}: no earlier step saved the name `{whole[1]}`")
        return names[whole[1]]

    def replace(match: re.Match) -> str:
        if match[1] not in names:
            raise PortfolioError(f"{step.where}: no earlier step saved the name `{match[1]}`")
        return str(names[match[1]])

    return NAME.sub(replace, value)


def _pick(data: Any, key: str, step: Step) -> Any:
    """Read a dotted path from an answer. A part of a list is a number, or `name=value` to find an item."""
    for part in key.split("."):
        try:
            if isinstance(data, list) and "=" in part:
                name, _, wanted = part.partition("=")
                data = next(item for item in data if str(item[name]) == wanted)
            elif isinstance(data, list):
                data = data[int(part)]
            else:
                data = data[part]
        except (KeyError, IndexError, StopIteration, TypeError, ValueError) as error:
            raise PortfolioError(f"{step.where}: the answer has no `{key}`") from error
    return data
