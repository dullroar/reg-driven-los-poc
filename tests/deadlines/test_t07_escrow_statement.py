"""A statement duty follows actual settlement, not consummation or a draft."""

from datetime import timedelta

import pytest

from los.deadlines.engine import deadlines_of
from los.operations.escrow import record_settlement
from los.operations.registry import Call


@pytest.mark.spec("DL-40", "N-19", "232", "AT-52")
def test_escrow_statement_deadline_uses_actual_settlement(rt, establish_escrow):
    now = rt.clock.now()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('a', ?, 'u')", (now.isoformat(),))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('r', 'a', ?, 'u')",
        (now.isoformat(),),
    )
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES ('settlement', ?, 'u')", (now.isoformat(),)
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-20', '1', 'credit_request', 'r', 'covered', '{}', ?)",
        (now.isoformat(),),
    )
    account = establish_escrow(rt, "a", "r", "u")
    rt.clock.set(now + timedelta(days=2))
    record_settlement(
        Call(
            rt,
            {"user_id": "u"},
            path={"application_id": "a", "credit_request_id": "r"},
            body={
                "account_event_id": account.event_id,
                "settlement_at": rt.clock.now(),
                "settlement_document_id": "settlement",
            },
        )
    )
    (duty,) = [d for d in deadlines_of(rt, "a") if d.deadline_rule_id == "DL-40"]
    assert duty.due_at == rt.clock.today() + timedelta(days=45)
    assert duty.status == "open"


@pytest.mark.spec("DL-40", "N-19", "232", "AT-52")
def test_escrow_statement_has_content_and_needs_matching_delivery(rt, establish_escrow):
    from los.operations.escrow import preview_statement, record_statement

    now = rt.clock.now()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('a', ?, 'u')", (now.isoformat(),))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('r', 'a', ?, 'u')",
        (now.isoformat(),),
    )
    rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('p', ?, 'u')", (now.isoformat(),))
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by) "
        "VALUES ('ap', 'a', 'p', ?, 'u')",
        (now.isoformat(),),
    )
    rt.store.set("application_party", "ap", "role", "applicant", source="seed", collected_by="u")
    rt.store.set("application_party", "ap", "liability", "primary", source="seed", collected_by="u")
    for doc in ("settlement", "statement", "delivery"):
        rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES (?, ?, 'u')", (doc, now.isoformat()))
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-20', '1', 'credit_request', 'r', 'covered', '{}', ?)",
        (now.isoformat(),),
    )
    account = establish_escrow(rt, "a", "r", "u")
    rt.clock.set(now + timedelta(days=2))
    path = {"application_id": "a", "credit_request_id": "r"}
    record_settlement(
        Call(
            rt,
            {"user_id": "u"},
            path=path,
            body={
                "account_event_id": account.event_id,
                "settlement_at": rt.clock.now(),
                "settlement_document_id": "settlement",
            },
        )
    )
    preview = preview_statement(Call(rt, {"user_id": "u"}, path={**path, "account_event_id": str(account.event_id)}))
    assert preview["mortgage_payment"] == "1000"
    assert preview["monthly_escrow"] == "100"
    assert preview["charges"][0]["source"] == "fictional bill"
    assert len(preview["trial_balance"]) == 12
    assert preview["cushion"] == "200"
    record_statement(
        Call(
            rt,
            {"user_id": "u"},
            path=path,
            body={
                "account_event_id": account.event_id,
                "recipient_party_id": "p",
                "provided_at": rt.clock.now(),
                "delivery_method": "in_person",
                "statement_document_id": "statement",
                "delivery_document_id": "delivery",
                "content_confirmed": True,
            },
        )
    )
    (duty,) = [d for d in deadlines_of(rt, "a") if d.deadline_rule_id == "DL-40"]
    assert duty.status == "met"
    row = rt.conn.execute(
        "SELECT template_id, content, content_sha256 FROM communication WHERE template_id='N-19'"
    ).fetchone()
    assert row is not None and "tax:" in row["content"] and len(row["content_sha256"]) == 64


def test_escrow_later_optional_account_has_own_first_payment(rt, establish_escrow):
    from datetime import date

    now = rt.clock.now()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('a', ?, 'u')", (now.isoformat(),))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('r', 'a', ?, 'u')",
        (now.isoformat(),),
    )
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES ('settlement', ?, 'u')", (now.isoformat(),)
    )
    rt.store.set("credit_request", "r", "first_payment_date", date(2026, 4, 1), source="seed", collected_by="u")
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-20', '1', 'credit_request', 'r', 'covered', '{}', ?)",
        (now.isoformat(),),
    )
    account = establish_escrow(rt, "a", "r", "u", loan_condition=False)
    record_settlement(
        Call(
            rt,
            {"user_id": "u"},
            path={"application_id": "a", "credit_request_id": "r"},
            body={
                "account_event_id": account.event_id,
                "settlement_at": now - timedelta(days=300),
                "settlement_document_id": "settlement",
            },
        )
    )
    (duty,) = [d for d in deadlines_of(rt, "a") if d.deadline_rule_id == "DL-40"]
    assert duty.due_at == rt.clock.today() + timedelta(days=45)


def test_escrow_conflicting_settlement_times_are_refused(rt, establish_escrow):
    from los.errors import FactError

    now = rt.clock.now()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('a', ?, 'u')", (now.isoformat(),))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('r', 'a', ?, 'u')",
        (now.isoformat(),),
    )
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES ('settlement', ?, 'u')", (now.isoformat(),)
    )
    account = establish_escrow(rt, "a", "r", "u")
    path = {"application_id": "a", "credit_request_id": "r"}
    body = {"account_event_id": account.event_id, "settlement_at": now, "settlement_document_id": "settlement"}
    record_settlement(Call(rt, {"user_id": "u"}, path=path, body=body))
    with pytest.raises(FactError, match="settlement"):
        record_settlement(
            Call(rt, {"user_id": "u"}, path=path, body={**body, "settlement_at": now - timedelta(days=1)})
        )


@pytest.mark.spec("DL-40", "AT-52")
@pytest.mark.parametrize(("coverage", "expected"), [("covered", "missed"), ("exempt", "not_applicable")])
def test_escrow_statement_missed_or_exempt_by_actual_scope(rt, establish_escrow, coverage, expected):
    now = rt.clock.now()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('a', ?, 'u')", (now.isoformat(),))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('r', 'a', ?, 'u')",
        (now.isoformat(),),
    )
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES ('settlement', ?, 'u')", (now.isoformat(),)
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at) "
        "VALUES ('AR-20', '1', 'credit_request', 'r', ?, '{}', ?)",
        (coverage, now.isoformat()),
    )
    account = establish_escrow(rt, "a", "r", "u")
    record_settlement(
        Call(
            rt,
            {"user_id": "u"},
            path={"application_id": "a", "credit_request_id": "r"},
            body={"account_event_id": account.event_id, "settlement_at": now, "settlement_document_id": "settlement"},
        )
    )
    rt.clock.set(now + timedelta(days=46))
    from los.deadlines.engine import sync

    sync(rt, "a")
    (duty,) = [d for d in deadlines_of(rt, "a") if d.deadline_rule_id == "DL-40"]
    assert duty.status == expected
