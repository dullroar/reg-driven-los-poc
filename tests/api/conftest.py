"""Fixtures for the API tests: a loaded temporary database and a client over the API application."""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from los.api.app import create_api_app
from los.catalog import load_catalog
from los.clock import INSTITUTION_ZONE, FixedClock
from los.db.connection import connect
from los.db.loader import load_reference, load_seed
from los.db.schema import init_db
from los.facts import FactStore
from los.operations import all_operations
from los.params import load_parameters
from tests.conftest import copy_database

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference"
SEED_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "seed"
NOW = datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


class Api:
    """A small client over the test client. `path` is the path below `/api/v1`."""

    def __init__(self, client: TestClient, db: Path) -> None:
        self.client = client
        self.db = db

    def get(self, path: str, user: str | None = None, **query):
        return self.client.get(f"/api/v1{path}", params=query, headers=self._headers(user))

    def post(self, path: str, body: dict | None = None, user: str | None = None):
        return self.client.post(
            f"/api/v1{path}", content=json.dumps(body if body is not None else {}), headers=self._headers(user)
        )

    @staticmethod
    def _headers(user: str | None) -> dict[str, str]:
        return {"X-LOS-User": user} if user else {}


def _initialize_template(path: Path) -> None:
    """Build the same seeded database used by the clients."""
    all_operations()  # imports every module that registers a reference loader or an event type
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
def api(db_path) -> Api:
    """The client of the API application (no screens)."""
    return Api(TestClient(create_api_app(db_path, REFERENCE_DIR)), db_path)


@pytest.fixture
def user_with(db_path):
    """`user_with(role)` gives the ID of a demonstration user that has the role."""

    def find(role: str) -> str:
        conn = connect(db_path)
        try:
            for row in conn.execute("SELECT user_id, roles FROM app_user ORDER BY user_id"):
                if role in json.loads(row["roles"]):
                    return row["user_id"]
        finally:
            conn.close()
        raise LookupError(f"no demonstration user has the role {role}")

    return find
