"""The APOR lookup and the rate spread (specification requirements 051 and 052)."""

from __future__ import annotations

import csv
import sqlite3
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from los.db.loader import reference_loader
from los.spec import implements


@reference_loader("apor.csv")
def load_apor(conn: sqlite3.Connection, path: Path) -> None:
    """Load `apor.csv` into the table `apor`."""
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            conn.execute(
                "INSERT OR REPLACE INTO apor (table_date, rate_type, term_years, apor) VALUES (?, ?, ?, ?)",
                (row["table_date"], row["rate_type"], int(row["term_years"]), row["apor"]),
            )


@implements("051", "052")
def lookup_apor(
    conn: sqlite3.Connection, rate_type: str, term_years: int, rate_set_date: date
) -> tuple[Decimal, date] | None:
    """Return `(apor, table_date)` of the newest table on or before the rate-set date, or `None`."""
    row = conn.execute(
        "SELECT apor, table_date FROM apor WHERE rate_type = ? AND term_years = ? AND table_date <= ? "
        "ORDER BY table_date DESC LIMIT 1",
        (rate_type, term_years, rate_set_date.isoformat()),
    ).fetchone()
    if row is None:
        return None
    return Decimal(row[0]), date.fromisoformat(row[1])


@implements("052")
def rate_spread(apr: Decimal, apor: Decimal) -> Decimal:
    """Return the APR less the APOR, in percentage points with 3 places."""
    return (apr - apor).quantize(Decimal("0.001"), ROUND_HALF_UP)
