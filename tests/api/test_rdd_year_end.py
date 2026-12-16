"""Institution-year events use explicit synthetic scope and external evidence."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from los.catalog import load_catalog
from los.db.connection import connect
from los.db.schema import init_db
from tests.api.conftest import REFERENCE_DIR
from tests.api.test_reports import COMPLIANCE, sql

ADMIN = "u-admin"


def scope(api, institution, year, reporter="reporter"):
    return api.post(
        "/reports/hmda-year-scope",
        {
            "institution_id": institution,
            "year": year,
            "reporter": reporter,
            "fixture_evidence": "Synthetic fixture authorization D13",
        },
        COMPLIANCE,
    )


def setup_institutions(api):
    for institution in ("fixture-one", "fixture-two", "fixture-unknown", "fixture-no"):
        sql(
            api,
            "INSERT INTO originating_institution (id, created_at, created_by) VALUES (?, ?, ?)",
            (institution, "2026-01-01T00:00:00Z", ADMIN),
        )


def read(api, institution, year):
    response = api.get(f"/reports/hmda-year-end/{institution}/{year}", COMPLIANCE)
    assert response.status_code == 200, response.text
    return response.json()


def run(api, today):
    return api.post("/jobs/daily", {"today": today}, ADMIN)


@pytest.mark.operation("hmda.record_year_scope")
@pytest.mark.operation("hmda.record_year_submission")
@pytest.mark.operation("hmda.year_end")
def test_year_end_scoped_catchup_and_submission(api):
    setup_institutions(api)
    for institution, year, state in (
        ("fixture-one", 2026, "reporter"),
        ("fixture-two", 2026, "reporter"),
        ("fixture-unknown", 2026, "unknown"),
        ("fixture-no", 2026, "nonreporter"),
        ("fixture-one", 2022, "reporter"),
        ("fixture-one", 2023, "reporter"),
    ):
        response = scope(api, institution, year, state)
        assert response.status_code == 200, response.text
    assert run(api, "2027-03-01").status_code == 200
    a = read(api, "fixture-one", 2026)
    assert a["event"]["effective_date"] == "2026-12-31"
    assert a["event"]["occurred_at"].startswith("2027-03-01")
    assert a["event"]["recorded_at"] == a["event"]["occurred_at"]
    assert a["event"]["due_date"] == "2027-03-01" and a["deadline_status"] == "open"
    assert read(api, "fixture-one", 2022)["event"]["due_date"] == "2023-03-01"
    assert read(api, "fixture-one", 2023)["event"]["due_date"] == "2024-03-01"
    assert read(api, "fixture-unknown", 2026)["event"] is None
    assert read(api, "fixture-no", 2026)["event"] is None
    assert read(api, "fixture-two", 2026)["submission"] is None
    body = {
        "submitted_at": "2027-02-26T09:00:00-07:00",
        "issuing_agency": "Demo agency",
        "acknowledgment": "Demo receipt",
        "certifier": "Demo certifier",
        "supporting_document": "Demo proof",
    }
    path = "/reports/hmda-year-end/fixture-one/2026/external-submission"
    assert api.post(path, {**body, "acknowledgment": ""}, COMPLIANCE).status_code == 422
    assert api.post("/reports/hmda-year-end/fixture-no/2026/external-submission", body, COMPLIANCE).status_code == 409
    response = api.post(path, body, COMPLIANCE)
    assert response.status_code == 200, response.text
    assert response.json()["deadline_status"] == "attested_timely"
    assert response.json()["submission_evidence"] == "attested_unverified"
    assert read(api, "fixture-two", 2026)["submission"] is None
    assert api.post(path, body, COMPLIANCE).status_code == 200
    assert api.post(path, {**body, "acknowledgment": "different"}, COMPLIANCE).status_code == 409
    assert run(api, "2027-03-01").status_code == 200
    assert len(sql(api, "SELECT * FROM hmda_year_event", fetch=True)) == 4


@pytest.mark.parametrize("year,due", [(2024, "2025-03-03"), (2025, "2026-03-02")])
def test_weekend_shift(api, year, due):
    setup_institutions(api)
    assert scope(api, "fixture-one", year).status_code == 200
    assert run(api, "2027-03-01").status_code == 200
    assert read(api, "fixture-one", year)["event"]["due_date"] == due


def test_concurrent_retry_and_replay(api):
    setup_institutions(api)
    assert scope(api, "fixture-one", 2026).status_code == 200
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: run(api, "2027-03-01"), range(2)))
    assert [r.status_code for r in responses] == [200, 200]
    assert len(sql(api, "SELECT * FROM hmda_year_event", fetch=True)) == 1
    conn = connect(api.db)
    try:
        init_db(conn, load_catalog(REFERENCE_DIR))
        assert conn.execute("SELECT COUNT(*) FROM hmda_year_event").fetchone()[0] == 1
    finally:
        conn.close()
    assert run(api, "2027-03-01").status_code == 200
    assert len(sql(api, "SELECT * FROM hmda_year_event", fetch=True)) == 1


def test_no_application_native_path_and_populated_replay(tmp_path):
    from datetime import date, datetime
    from zoneinfo import ZoneInfo

    from los.clock import INSTITUTION_ZONE, FixedClock
    from los.db.loader import load_reference
    from los.params import load_parameters
    from los.runtime import close_runtime, open_runtime
    from los.services.daily import run_daily

    path = tmp_path / "empty.sqlite3"
    conn = connect(path)
    catalog = load_catalog(REFERENCE_DIR)
    init_db(conn, catalog)
    load_reference(conn, REFERENCE_DIR)
    load_parameters(conn, REFERENCE_DIR)
    # Simulate an existing database from before the institution-year tables.
    conn.execute("DROP TABLE hmda_year_submission")
    conn.execute("DROP TABLE hmda_year_event")
    conn.execute("DROP TABLE hmda_year_scope")
    conn.execute(
        "INSERT INTO hmda_external_submission VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (2026, "2027-02-26T09:00:00-07:00", "agency", "old", "certifier", "document", "2027-03-01", "user"),
    )
    conn.execute(
        "INSERT INTO hmda_register_row VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("old-app", "old-request", "2026Q4", '{"value":1}', 1, "[]", "2026-12-31"),
    )
    conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("old-request", "2026Q4", '{"source":"old"}'))
    conn.execute("INSERT INTO hmda_quarter_lock VALUES (?, ?, ?)", ("2026Q4", "2027-01-01", "user"))
    init_db(conn, catalog)
    assert conn.execute("SELECT acknowledgment FROM hmda_external_submission").fetchone()[0] == "old"
    assert conn.execute("SELECT sources FROM hmda_register_lineage").fetchone()[0] == '{"source":"old"}'
    conn.execute(
        "INSERT INTO originating_institution (id, created_at, created_by) VALUES (?, ?, ?)",
        ("fixture-empty", "2026-01-01", "fixture"),
    )
    conn.execute(
        "INSERT INTO hmda_year_scope VALUES (?, ?, ?, ?, ?, ?)",
        ("fixture-empty", 2026, "reporter", "Synthetic D13 fixture", "2026-12-01", "fixture"),
    )
    conn.execute(
        "INSERT INTO hmda_year_scope VALUES (?, ?, ?, ?, ?, ?)",
        ("fixture-empty", 2027, "reporter", "Synthetic D13 fixture", "2026-12-01", "fixture"),
    )
    assert conn.execute("SELECT count(*) FROM application").fetchone()[0] == 0
    conn.close()
    rt = open_runtime(
        path, clock=FixedClock(datetime(2027, 3, 1, 9, tzinfo=ZoneInfo(INSTITUTION_ZONE))), reference_dir=REFERENCE_DIR
    )
    try:
        run_daily(rt, date(2028, 1, 1))  # A future override cannot advance the actual clock.
        run_daily(rt, date(2027, 3, 1))
        row = rt.conn.execute("SELECT * FROM hmda_year_event").fetchone()
        assert row["institution_id"] == "fixture-empty" and row["effective_date"] == "2026-12-31"
        assert rt.conn.execute("SELECT count(*) FROM hmda_year_event").fetchone()[0] == 1
        assert rt.conn.execute("SELECT count(*) FROM hmda_year_submission").fetchone()[0] == 0
        assert rt.conn.execute('SELECT "row" FROM hmda_register_row').fetchone()[0] == '{"value":1}'
        init_db(rt.conn, catalog)
        assert rt.conn.execute("SELECT count(*) FROM hmda_year_event").fetchone()[0] == 1
    finally:
        close_runtime(rt)
