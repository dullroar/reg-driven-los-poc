"""Fixtures that many tests share: the real catalog, a new database and a fixed clock."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from los.catalog import load_catalog
from los.clock import INSTITUTION_ZONE, FixedClock
from los.db.connection import connect
from los.db.loader import load_reference, load_seed
from los.db.schema import init_db
from los.params import load_parameters
from los.runtime import runtime_for

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"
SEED_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "seed"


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
def rt(conn, catalog, clock):
    """A runtime over a new in-memory database with the reference files and the parameters loaded."""
    load_reference(conn, REFERENCE_DIR)
    load_parameters(conn, REFERENCE_DIR)
    return runtime_for(conn, catalog, clock, REFERENCE_DIR)


@pytest.fixture
def seeded_rt(rt):
    """The `rt` runtime with the fixed seed copy in `tests/fixtures/seed/` loaded."""
    load_seed(rt.conn, rt.catalog, rt.store, SEED_DIR)
    return rt


@pytest.fixture
def clock():
    """A fixed clock at 2027-03-01T09:00 in the institution zone."""
    return FixedClock(datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE)))
