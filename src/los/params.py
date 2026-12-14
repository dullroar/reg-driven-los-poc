"""Effective-dated parameters with dual approval of changes (Part II section 1, control IC-7).

Parameters are configuration, not loan data. Each one has versions. A read gives the value in effect on a
date and the ID of the version, so a determination can record the version that it used.

The loaders read `data/reference/parameters/*.csv`, `annual_tables.csv` and `territory.csv`.
The hook `los.db.loader.reference_loader` may not exist yet, so `load_parameters` is a plain function.
A later step can register it with the hook.
"""

from __future__ import annotations

import csv
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from los.clock import Clock, default_clock
from los.db.connection import transaction
from los.errors import ControlError, FactError
from los.spec import implements
from los.types import decode, new_id

SET_TYPE = "Set"
LOADER_USER = "reference-load"
ANNUAL_VALUE_TYPE = "Money"
_PARAMETER_COLUMNS = (
    "parameter",
    "scope",
    "value",
    "type",
    "unit",
    "effective_from",
    "effective_to",
    "mark",
    "source",
    "decision",
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _check_value(value: str, type_name: str) -> None:
    """Refuse a value that does not decode for its type."""
    if type_name != SET_TYPE:
        decode(value, type_name)


def load_parameters(
    conn: sqlite3.Connection, reference_dir: str | Path, *, loaded_at: str | None = None
) -> dict[str, int]:
    """Load the parameter files, the annual tables and the territory into the database.

    A second run adds no row: a version that exists (same name and `effective_from`) is kept as it is.
    Return the counts of new rows: `{"parameters": n, "annual_values": n, "counties": n}`.
    """
    root = Path(reference_dir)
    from los.suite_data import project_reference

    repository = Path(__file__).resolve().parents[2]
    if root.resolve() == (repository / "data/reference").resolve():
        project_reference(repository)
    stamp = loaded_at or default_clock().now().isoformat()
    counts = {"parameters": 0, "annual_values": 0, "counties": 0}
    with transaction(conn):
        for path in sorted((root / "parameters").glob("*.csv")):
            for row in _read_csv(path):
                _check_value(row["value"], row["type"])
                values: list[str | None] = [row.get(column) or "" for column in _PARAMETER_COLUMNS]
                if not values[6]:  # an empty effective_to means no end date
                    values[6] = None
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO parameter (parameter, scope, value, type, unit, effective_from,"
                    " effective_to, mark, source, decision, approved_by, approved_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (*values, LOADER_USER, stamp),
                )
                counts["parameters"] += cursor.rowcount
        annual = root / "annual_tables.csv"
        if annual.exists():
            for row in _read_csv(annual):
                decode(row["value"], ANNUAL_VALUE_TYPE)
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO annual_table (table_name, year, key, value, source) VALUES (?,?,?,?,?)",
                    (row["table_name"], int(row["year"]), row["key"], row["value"], row.get("source", "")),
                )
                counts["annual_values"] += cursor.rowcount
        territory = root / "territory.csv"
        if territory.exists():
            for row in _read_csv(territory):
                cursor = conn.execute(
                    "INSERT OR IGNORE INTO territory (state_fips, county_fips, county_name) VALUES (?,?,?)",
                    (row["state_fips"], row["county_fips"], row.get("county_name", "")),
                )
                counts["counties"] += cursor.rowcount
    return counts


def _day(value: date | str) -> str:
    return value.isoformat() if isinstance(value, date) else date.fromisoformat(value).isoformat()


class Params:
    """Read parameters and change them with two users."""

    def __init__(self, conn: sqlite3.Connection, clock: Clock | None = None) -> None:
        self.conn = conn
        self.clock = clock or default_clock()

    def get(self, name: str, as_of: date | str) -> tuple[Any, int] | None:
        """Return `(value, version_id)` of the parameter in effect on `as_of`, or `None`.

        A name with two dots (`conforming_limit.2027.baseline_1_unit`) reads `annual_table`.
        A parameter of type `Set` (`chartered_territory`) gives the frozen set of county codes.
        """
        if name.count(".") == 2:
            return self._get_annual(name)
        day = _day(as_of)
        row = self.conn.execute(
            "SELECT parameter_version_id, value, type FROM parameter WHERE parameter = ? AND effective_from <= ?"
            " AND (effective_to IS NULL OR effective_to >= ?) ORDER BY effective_from DESC LIMIT 1",
            (name, day, day),
        ).fetchone()
        if row is None:
            return None
        if row["type"] == SET_TYPE:
            counties = self.conn.execute("SELECT county_fips FROM territory").fetchall()
            return frozenset(county[0] for county in counties), int(row["parameter_version_id"])
        return decode(row["value"], row["type"]), int(row["parameter_version_id"])

    def _get_annual(self, name: str) -> tuple[Any, int] | None:
        table_name, year, key = name.split(".")
        if not year.isdigit():
            return None
        row = self.conn.execute(
            "SELECT annual_table_id, value FROM annual_table WHERE table_name = ? AND year = ? AND key = ?",
            (table_name, int(year), key),
        ).fetchone()
        if row is None:
            return None
        return decode(row["value"], ANNUAL_VALUE_TYPE), int(row["annual_table_id"])

    @implements("IC-7")
    def propose_change(
        self, name: str, new_value: str, effective_from: date | str, proposed_by: str, *, source: str
    ) -> str:
        """Record a proposed change. Return the change ID. A second user must approve it.

        `source` is the citation or the decision of the institution that supports the value (section 1.2).
        """
        latest = self.conn.execute(
            "SELECT type FROM parameter WHERE parameter = ? ORDER BY effective_from DESC LIMIT 1", (name,)
        ).fetchone()
        if latest is None:
            raise FactError(f"unknown parameter '{name}'")
        if not proposed_by:
            raise ControlError("a change needs a proposer", spec_ids=("IC-7",))
        if latest["type"] == SET_TYPE:
            raise FactError(f"the parameter '{name}' is a set that comes from a file")
        _check_value(new_value, latest["type"])
        if not source.strip():
            raise FactError("a change needs a source: a citation or a decision of the institution")
        change_id = new_id()
        self.conn.execute(
            "INSERT INTO parameter_change (change_id, parameter, new_value, effective_from, proposed_by, proposed_at,"
            " source, status) VALUES (?,?,?,?,?,?,?, 'proposed')",
            (
                change_id,
                name,
                new_value,
                _day(effective_from),
                proposed_by,
                self.clock.now().isoformat(),
                source.strip(),
            ),
        )
        return change_id

    @implements("IC-7")
    def approve_change(self, change_id: str, approved_by: str) -> int:
        """Approve a change. Return the ID of the new version.

        The approver must be another user than the proposer. The old version ends no later than the day before
        the new one starts. No version is deleted.
        """
        change = self.conn.execute("SELECT * FROM parameter_change WHERE change_id = ?", (change_id,)).fetchone()
        if change is None:
            raise FactError(f"unknown change '{change_id}'")
        if change["status"] != "proposed":
            raise ControlError("the change is approved already", spec_ids=("IC-7",))
        if not approved_by or approved_by == change["proposed_by"]:
            raise ControlError("another user than the proposer must approve the change", spec_ids=("IC-7",))
        start = change["effective_from"]
        with transaction(self.conn):
            old = self.conn.execute(
                "SELECT * FROM parameter WHERE parameter = ? AND effective_from <= ?"
                " ORDER BY effective_from DESC LIMIT 1",
                (change["parameter"], start),
            ).fetchone()
            later = self.conn.execute(
                "SELECT 1 FROM parameter WHERE parameter = ? AND effective_from >= ?", (change["parameter"], start)
            ).fetchone()
            if old is None or later is not None:
                raise ControlError(
                    "the change must start after the latest version of the parameter", spec_ids=("IC-7",)
                )
            before = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
            if old["effective_to"] is None or old["effective_to"] > before:
                self.conn.execute(
                    "UPDATE parameter SET effective_to = ? WHERE parameter_version_id = ?",
                    (before, old["parameter_version_id"]),
                )
            now = self.clock.now().isoformat()
            cursor = self.conn.execute(
                "INSERT INTO parameter (parameter, scope, value, type, unit, effective_from, effective_to, mark,"
                " source, decision, approved_by, approved_at) VALUES (?,?,?,?,?,?,NULL,?,?,?,?,?)",
                (
                    old["parameter"],
                    old["scope"],
                    change["new_value"],
                    old["type"],
                    old["unit"],
                    start,
                    old["mark"],
                    change["source"],
                    old["decision"],
                    approved_by,
                    now,
                ),
            )
            self.conn.execute(
                "UPDATE parameter_change SET status = 'approved', approved_by = ?, approved_at = ? WHERE change_id = ?",
                (approved_by, now, change_id),
            )
        return int(cursor.lastrowid)
