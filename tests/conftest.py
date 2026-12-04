"""Fixtures that many tests share: the real catalog, a new database and a fixed clock."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from los.catalog import load_catalog
from los.clock import INSTITUTION_ZONE, FixedClock
from los.db.connection import connect
from los.db.schema import init_db

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"


@pytest.fixture(scope="session")
def catalog():
    """The real catalog, loaded from `data/reference/`."""
    return load_catalog(REFERENCE_DIR)


@pytest.fixture
def conn(catalog):
    """A new in-memory database with `init_db` applied."""
    connection = connect(":memory:")
    init_db(connection, catalog)
    yield connection
    connection.close()


@pytest.fixture
def clock():
    """A fixed clock at 2027-03-01T09:00 in the institution zone."""
    return FixedClock(datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
