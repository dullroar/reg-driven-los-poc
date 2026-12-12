from tests.api.test_decisions import APP, PARTY, REQUEST, prepare, runtime, set_fact, set_status
from tests.web.conftest import sign_in

PAGE = f"/applications/{APP}/decision"
FORM = f'action="{PAGE}/compensating-control"'
DENY = {"decision": "deny", "risk_rating": "7", "reason_1": "repayment_capacity"}


def test_hidden_two_duties_form_requires_actual_separation_refusal_and_authorized_role(client, db_path):
    set_status(db_path, "underwriting")
    prepare(db_path)
    sign_in(client, "u-uw1")
    assert FORM not in client.get(PAGE).text
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "2000000.00", "applicant_stated")
    authority = client.post(PAGE, data=DENY)
    assert authority.status_code == 403
    assert FORM not in authority.text
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "10000.00", "applicant_stated")
    rt = runtime(db_path)
    try:
        rt.conn.execute(
            "INSERT INTO financial_statement (id, party_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("d02-fs", PARTY, "2027-03-01T09:00:00-07:00", "u-uw1"),
        )
        rt.conn.execute(
            "INSERT INTO income_line (id, financial_statement_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("d02-income", "d02-fs", "2027-03-01T09:00:00-07:00", "u-uw1"),
        )
        rt.store.set(
            "income_line",
            "d02-income",
            "amount",
            "90000.00",
            source="applicant_stated",
            collected_by="u-uw1",
            change_reason="D02 fixture",
        )
        rt.conn.commit()
    finally:
        rt.conn.close()
    blocked = client.post(PAGE, data=DENY)
    assert blocked.status_code == 403, blocked.text
    assert FORM in blocked.text
    sign_in(client, "u-comp")
    assert FORM not in client.get(PAGE).text
