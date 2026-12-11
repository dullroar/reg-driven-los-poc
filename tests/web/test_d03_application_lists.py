"""Application records and daily job summaries are visible to their users."""

from decimal import Decimal

from los.catalog import load_catalog
from los.clock import FixedClock
from los.db.connection import connect
from los.facts import FactStore
from tests.web.conftest import NOW, REFERENCE_DIR, sign_in


def test_recipient_shows_recorded_party(client):
    sign_in(client, "u-officer")
    response = client.post("/applications/s01-app-1/notice-recipient", data={"party_id": "s01-party-1"})
    assert response.status_code == 303
    page = client.get("/applications/s01-app-1").text
    assert "Current notice recipient" in page
    assert "Rowan Meadowbrook" in page.split("Current notice recipient", 1)[1].split("</p>", 1)[0]


def test_documents_list_shows_recorded_document(client):
    sign_in(client, "u-officer")
    response = client.post(
        "/applications/s01-app-1/documents", data={"document_type": "appraisal_report", "source": "Example provider"}
    )
    assert response.status_code == 303
    page = client.get("/applications/s01-app-1").text
    assert "Example provider" in page


def test_contact_shows_party_address_to_csr(client):
    sign_in(client, "u-csr")
    page = client.get("/applications/s01-app-1")
    assert page.status_code == 200
    assert "100 Example Lane" in page.text


def _record_items(db_path):
    conn = connect(db_path)
    try:
        store = FactStore(conn, load_catalog(REFERENCE_DIR), FixedClock(NOW))
        for table, parent, parent_id in (
            ("fee", "credit_request_id", "s01-cr-1"),
            ("insurance_policy", "collateral_id", "s01-col-1"),
            ("loan", "credit_request_id", "s01-cr-1"),
        ):
            conn.execute(
                f"INSERT INTO {table} (id, {parent}, created_at, created_by) VALUES (?, ?, ?, ?)",
                ("d03-" + table, parent_id, NOW.isoformat(), "u-officer"),
            )
        for entity, values in {
            "fee": {"fee_type": "appraisal", "amount": Decimal("123.45")},
            "insurance_policy": {
                "carrier": "Example Mutual",
                "policy_number": "P-123",
                "building_coverage": Decimal("123000"),
            },
            "loan": {
                "accounting_classification": "Example classification",
                "cecl_segment": "residential_real_estate",
            },
        }.items():
            for attribute, value in values.items():
                store.set(entity, "d03-" + entity, attribute, value, source="staff_observed", collected_by="u-officer")
        conn.commit()
    finally:
        conn.close()


def test_fees_list_shows_recorded_fee(client, db_path):
    _record_items(db_path)
    sign_in(client, "u-officer")
    page = client.get("/applications/s01-app-1").text
    assert "Appraisal fee" in page and "123.45 USD" in page


def test_policies_and_booked_classification_show_recorded_items(client, db_path):
    _record_items(db_path)
    sign_in(client, "u-officer")
    page = client.get("/applications/s01-app-1").text
    assert "Example Mutual" in page and "P-123" in page
    assert "Example classification" in page
    assert "residential real estate" in page and "residential_real_estate" not in page


def test_job_summary_names_missed_applications(client, db_path):
    conn = connect(db_path)
    try:
        event_id = conn.execute(
            "INSERT INTO event (application_id, event_type, occurred_at, recorded_at, recorded_by) "
            "VALUES ('s01-app-1', 'application_received', ?, ?, 'u-officer')",
            (NOW.isoformat(), NOW.isoformat()),
        ).lastrowid
        for rule, status, kind in (
            ("D03-LEGAL", "open", "M"),
            ("D03-OLD", "missed", "M"),
            ("D03-WARNING", "open", "O"),
        ):
            conn.execute(
                "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, "
                "status, class, created_at) VALUES ('s01-app-1', ?, ?, 's01-app-1', '2027-02-01', ?, ?, '2027-02-01')",
                (rule, event_id, status, kind),
            )
        conn.commit()
    finally:
        conn.close()
    sign_in(client, "u-admin")
    page = client.post("/admin/jobs/daily")
    assert page.status_code == 200
    summary = page.text.split('id="daily-summary"', 1)[1]
    assert "Missed legal deadlines</dt><dd>1" in summary
    assert summary.count('href="/applications/s01-app-1"') == 1
    repeat = client.post("/admin/jobs/daily").text.split('id="daily-summary"', 1)[1]
    assert "Missed legal deadlines</dt><dd>0" in repeat
    assert 'href="/applications/s01-app-1"' not in repeat


def test_documents_list_shows_verification_request_and_credit_request(client, db_path):
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT INTO event (application_id, event_type, occurred_at, recorded_at, recorded_by, payload) "
            "VALUES ('s01-app-1', 'verification_documents_requested', ?, ?, 'u-officer', ?)",
            (NOW.isoformat(), NOW.isoformat(), '{"credit_request_id":"s01-cr-1","document_type":"tax_return"}'),
        )
        conn.commit()
    finally:
        conn.close()
    sign_in(client, "u-officer")
    page = client.get("/applications/s01-app-1").text.split("<h2>Documents asked for</h2>", 1)[1]
    assert "Tax return" in page.split("</ul>", 1)[0]
    assert "250,000" in page.split("</ul>", 1)[0]


def test_contact_points_are_visible_to_csr_only(client, db_path):
    conn = connect(db_path)
    try:
        store = FactStore(conn, load_catalog(REFERENCE_DIR), FixedClock(NOW))
        store.set(
            "party",
            "s01-party-1",
            "contact_points",
            {"phone": "555-0100"},
            source="staff_observed",
            collected_by="u-officer",
        )
        conn.commit()
    finally:
        conn.close()
    sign_in(client, "u-csr")
    assert "555-0100" in client.get("/applications/s01-app-1").text
    sign_in(client, "u-officer")
    assert "555-0100" not in client.get("/applications/s01-app-1").text


def test_recipient_appraiser_home_has_number_and_principal_applicant(client):
    from tests.web.test_appraiser import order

    order(client)
    sign_in(client, "u-appraiser")
    page = client.get("/").text
    section = page.split('data-section="appraiser"', 1)[1].split("</section>", 1)[0]
    assert "Application number" in section
    assert "Principal applicant" in section
    assert "Rowan Meadowbrook" in section
