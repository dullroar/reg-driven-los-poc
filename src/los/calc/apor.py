"""The APOR lookup and the rate spread (specification requirements 051 and 052)."""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal

from los.db.loader import load_apor as load_apor
from los.spec import implements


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
    """Return the APR less the APOR without rounding at a coverage threshold."""
    return apr - apor
