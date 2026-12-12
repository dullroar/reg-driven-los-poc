"""Fixtures for the screen tests: a loaded temporary database and a client over the web application."""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from los.catalog import load_catalog
from los.clock import INSTITUTION_ZONE, FixedClock
from los.db.connection import connect
from los.db.loader import load_reference, load_seed
from los.db.schema import init_db
from los.facts import FactStore
from los.params import load_parameters
from los.web.app import create_app
from tests.conftest import copy_database

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference"
SEED_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "seed"
NOW = datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def _initialize_template(path: Path) -> None:
    """Build the same seeded database used by the clients."""
    catalog = load_catalog(REFERENCE_DIR)
    conn = connect(path)
    try:
        init_db(conn, catalog)
        load_reference(conn, REFERENCE_DIR)
        load_parameters(conn, REFERENCE_DIR)
        load_seed(conn, catalog, FactStore(conn, catalog, FixedClock(NOW)), SEED_DIR)
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('demo_now', ?)", (NOW.isoformat(),))
    finally:
        conn.close()


@pytest.fixture(scope="session")
def _database_template(tmp_path_factory) -> Path:
    """Build one private template in each test process."""
    path = tmp_path_factory.mktemp("database-template") / "los.sqlite3"
    _initialize_template(path)
    return path


@pytest.fixture
def db_path(tmp_path, _database_template) -> Path:
    """Give each test an independent copy of the seeded database."""
    path = tmp_path / "los.sqlite3"
    copy_database(_database_template, path)
    return path


@pytest.fixture
def client(db_path) -> TestClient:
    return TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)


def sign_in(client: TestClient, user_id: str):
    """Sign in as the user and keep the cookie in the client."""
    return client.post("/sign-in", data={"user_id": user_id})


@pytest.fixture
def user_with(db_path):
    def find(role: str, *, without: str | None = None) -> str:
        conn = connect(db_path)
        try:
            for row in conn.execute("SELECT user_id, roles FROM app_user ORDER BY user_id"):
                roles = json.loads(row["roles"])
                if role in roles and (without is None or without not in roles):
                    return row["user_id"]
        finally:
            conn.close()
        raise LookupError(f"no demonstration user has the role {role}")

    return find
