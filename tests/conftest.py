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


def copy_database(source: Path, destination: Path) -> None:
    """Copy a database with SQLite, leaving both connections closed."""
    source_conn = connect(source)
    try:
        destination_conn = connect(destination)
        try:
            source_conn.backup(destination_conn)
        finally:
            destination_conn.close()
    finally:
        source_conn.close()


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


@pytest.fixture
def establish_escrow():
    """Create fictional account evidence through the production operation."""
    from datetime import timedelta

    from los.operations.escrow import establish
    from los.operations.registry import Call
    from los.workflow.events import events_of

    def record(rt, application_id, request_id, by, *, loan_condition=True, payment_basis=None, other_monthly=None):
        document = f"escrow-source-{application_id}"
        rt.conn.execute(
            "INSERT OR IGNORE INTO document (id, created_at, created_by) VALUES (?, ?, ?)",
            (document, rt.clock.now().isoformat(), by),
        )
        first = rt.clock.today() + timedelta(days=30)
        establish(
            Call(
                rt,
                {"user_id": by},
                path={"application_id": application_id, "credit_request_id": request_id},
                body={
                    "established_at": rt.clock.now(),
                    "analysis_at": rt.clock.now() - timedelta(seconds=1),
                    "analysis_document_id": document,
                    "account_document_id": document,
                    "first_payment_date": first,
                    "charges": [
                        {
                            "kind": "tax",
                            "amount": "1200",
                            "disbursement_date": first.isoformat(),
                            "source": "fictional bill",
                            "deadlines_reviewed": True,
                            "document_id": document,
                        }
                    ],
                    "loan_condition": loan_condition,
                    "mortgage_payment": "1000",
                    "payment_basis": payment_basis,
                    "other_monthly": other_monthly,
                    "payment_document_id": document if payment_basis else None,
                },
            )
        )
        return events_of(rt, application_id, "escrow_account_established")[-1]

    return record
