"""The compliance file over HTTP, with no screen."""

import pytest

from los.db.connection import connect
from tests.reports.test_compliance_file import MONITORING_VALUES, api_of, book_a_home_loan, deny_a_loan, user_of


def path_of(application_id: str) -> str:
    return f"/applications/{application_id}/compliance-file"


def count_rows(db_path) -> dict[str, int]:
    conn = connect(db_path)
    try:
        tables = ("fact", "event", "determination", "deadline", "communication", "access_log")
        return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
    finally:
        conn.close()


@pytest.mark.operation("compliance_file.get")
def test_a_booked_loan_has_its_compliance_file(tmp_path):
    db_path, application_id = book_a_home_loan(tmp_path / "booked.sqlite3")
    response = api_of(db_path).get(path_of(application_id), user_of(db_path, "compliance"))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["head"]["status"] == "booked"
    assert body["head"]["audit"]["not_run"]
    assert all(item["status"] in {"matched", "conflict"} for item in body["head"]["audit"]["comparisons"])
    consummation = next(
        item for item in body["head"]["audit"]["comparisons"] if item["check"] == "consummation_event_loan_time"
    )
    assert consummation["status"] == "matched"
    assert consummation["event"]["event_id"] and consummation["loan"]["fact_id"]
    assert consummation["event"]["recorded_at"] and consummation["loan"]["recorded_at"]
    assert len(body["regimes"]) == 15
    assert any(item["regime_id"] == "respa" for item in body["regimes"])
    assert body["decision"]["items"][0]["decision"] == "approve"
    assert body["people"]["released_funds"]

    # A synthetic changed fact retains the same scoped event and loan identity.
    from datetime import timedelta

    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import NOW, REFERENCE_DIR

    rt = open_runtime(db_path, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        old = rt.store.get("loan", consummation["loan"]["loan_id"], "consummated_at")
        changed = rt.store.set(
            "loan",
            old.entity_id,
            "consummated_at",
            old.value + timedelta(minutes=1),
            source=old.source,
            collected_by="u-officer",
            change_reason="Fictional correction",
        )
    finally:
        close_runtime(rt)
    found = api_of(db_path).get(path_of(application_id), user_of(db_path, "examiner")).json()
    conflict = next(
        item for item in found["head"]["audit"]["comparisons"] if item["check"] == "consummation_event_loan_time"
    )
    assert conflict["status"] == "conflict" and conflict["loan"]["fact_id"] == changed.fact_id
    assert conflict["event"]["event_id"] == consummation["event"]["event_id"]


@pytest.mark.operation("compliance_file.get")
@pytest.mark.spec("MI-2")
def test_staff_and_the_examiner_read_a_denied_loan_and_nothing_changes(tmp_path):
    db_path, application_id = deny_a_loan(tmp_path / "denied.sqlite3")
    api = api_of(db_path)
    before = count_rows(db_path)
    for role in ("loan_officer", "underwriter", "compliance", "examiner"):
        response = api.get(path_of(application_id), user_of(db_path, role))
        assert response.status_code == 200, response.text
        assert response.json()["decision"]["items"][0]["decision"] == "deny"
        assert not any(value in response.text for value in MONITORING_VALUES.values())
    assert count_rows(db_path) == before
    refused = api.get(path_of(application_id), user_of(db_path, "appraiser"))
    assert refused.status_code == 403
    assert api.get(path_of("nothing"), user_of(db_path, "compliance")).status_code == 404
    assert api.get(path_of(application_id)).status_code == 401


def test_examiner_file_distinguishes_same_source_spread_conflict_and_missing_checks(api):
    import json
    from decimal import Decimal

    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import NOW, REFERENCE_DIR
    from tests.api.test_decisions import APP, REQUEST

    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.conn.execute(
            "INSERT INTO pricing_terms (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("AUD-PRICING", REQUEST, NOW.isoformat(), "u-officer"),
        )
        fact = rt.store.set(
            "pricing_terms",
            "AUD-PRICING",
            "rate_spread",
            Decimal("1.250"),
            source="system_derived",
            collected_by="u-officer",
        )
        rt.conn.execute(
            "UPDATE determination SET superseded_at=? WHERE rule_id='AR-05' AND subject_id=? AND superseded_at IS NULL",
            (NOW.isoformat(), REQUEST),
        )
        rt.conn.execute(
            "INSERT INTO determination (rule_id,rule_version,subject_entity,subject_id,outcome,details,facts_read,"
            "evaluated_at,cites,missing_facts) VALUES ('AR-05','2','credit_request',?,'hpml',?,?,?,?,?)",
            (
                REQUEST,
                json.dumps({"rate_spread": "1.250"}),
                json.dumps({"pricing_terms:AUD-PRICING:rate_spread": str(fact.fact_id)}),
                NOW.isoformat(),
                json.dumps(["12 CFR 1026.35", "Fictional authority Z", "Fictional authority Z"]),
                json.dumps(["credit_request:s01-cr-1:example_missing"]),
            ),
        )
        rt.conn.execute(
            'INSERT INTO hmda_register_row (application_id,credit_request_id,quarter,"row",validated,problems,'
            "built_at) VALUES (?,?,?, ?,1,'[]',?)",
            (APP, REQUEST, "2027Q1", json.dumps({"rate_spread": "1.500", "hpml": True}), NOW.isoformat()),
        )
        rt.conn.execute(
            "INSERT INTO hmda_register_lineage (credit_request_id,quarter,sources) VALUES (?,?,?)",
            (REQUEST, "2027Q1", json.dumps({"rate_spread": [{"kind": "fact", "id": fact.fact_id}]})),
        )
        rt.conn.execute(
            "INSERT INTO pricing_terms (id,credit_request_id,created_at,created_by) VALUES (?,?,?,?)",
            ("AUD-OTHER", REQUEST, NOW.isoformat(), "u-officer"),
        )
        other = rt.store.set(
            "pricing_terms",
            "AUD-OTHER",
            "rate_spread",
            Decimal("2.000"),
            source="system_derived",
            collected_by="u-officer",
        )
        for quarter, value, refs in (
            ("2027Q2", "1.250", [fact.fact_id]),
            ("2027Q3", "1.900", [fact.fact_id, other.fact_id]),
            ("2027Q4", "1.900", [fact.fact_id]),
        ):
            rt.conn.execute(
                'INSERT INTO hmda_register_row (application_id,credit_request_id,quarter,"row",validated,problems,'
                "built_at) VALUES (?,?,?, ?,1,'[]',?)",
                (
                    APP,
                    REQUEST,
                    quarter,
                    json.dumps({"rate_spread": value, "hpml": True}),
                    "2027-02-01T00:00:00-06:00" if quarter == "2027Q4" else NOW.isoformat(),
                ),
            )
            rt.conn.execute(
                "INSERT INTO hmda_register_lineage (credit_request_id,quarter,sources) VALUES (?,?,?)",
                (
                    REQUEST,
                    quarter,
                    json.dumps({"rate_spread": [{"kind": "fact", "id": identifier} for identifier in refs]}),
                ),
            )
        for quarter in ("2027Q1", "2027Q2", "2027Q3", "2027Q4"):
            rt.conn.execute(
                "INSERT INTO hmda_quarter_lock (quarter,locked_at,locked_by) VALUES (?,?,?)",
                (quarter, NOW.isoformat(), "u-compliance"),
            )
        rt.conn.commit()
    finally:
        close_runtime(rt)
    response = api.get(path_of(APP), "u-exam")
    assert response.status_code == 200, response.text
    audit = response.json()["head"]["audit"]
    conflict = next(item for item in audit["comparisons"] if item["check"] == "hpml_hmda_rate_spread")
    assert conflict["status"] == "conflict"
    assert conflict["credit_request_id"] == REQUEST
    assert conflict["fact_id"] == fact.fact_id
    assert conflict["hpml"]["value"] == "1.250" and conflict["hmda"]["value"] == "1.500"
    assert conflict["source"]["recorded_at"] and conflict["hpml"]["recorded_at"]
    assert conflict["hmda"]["recorded_at"] and conflict["hmda"]["locked_at"]
    from tests.web.test_compliance_file import page_of

    page = page_of(api.db, APP, "examiner")
    assert page.status_code == 200
    assert "HPML and HMDA rate spread" in page.text and "Conflict" in page.text
    assert "1.250" in page.text and "1.500" in page.text
    assert "Fictional authority Z" in page.text
    assert all(value not in page.text for value in MONITORING_VALUES.values())
    assert (
        next(item for item in audit["comparisons"] if item["check"] == "hpml_source_rate_spread")["status"] == "matched"
    )
    matched = next(
        item
        for item in audit["comparisons"]
        if item["check"] == "hpml_hmda_rate_spread" and item["hmda"]["quarter"] == "2027Q2"
    )
    assert matched["status"] == "matched"
    assert any(
        item.get("quarter") == "2027Q3" and item["check"] == "hpml_hmda_rate_spread" for item in audit["not_run"]
    )
    assert not any(item.get("hmda", {}).get("quarter") == "2027Q3" for item in audit["comparisons"])
    assert any(
        item.get("quarter") == "2027Q4" and item["check"] == "hpml_hmda_rate_spread" for item in audit["not_run"]
    )
    assert not any(item.get("hmda", {}).get("quarter") == "2027Q4" for item in audit["comparisons"])
    assert audit["not_run"]
    assert any(item["rule_id"] == "AR-05" for item in audit["missing_evidence"])
    assert [item["citation"] for item in audit["citation_review"]["unresolved"]] == ["Fictional authority Z"]
    assert [item["citation"] for item in audit["citation_review"]["duplicates"]] == ["Fictional authority Z"]
    conn = connect(api.db)
    try:
        conn.execute(
            "UPDATE determination SET details = ? WHERE rule_id = 'AR-05' AND subject_id = ? AND superseded_at IS NULL",
            (json.dumps({"rate_spread": "1.251"}), REQUEST),
        )
        conn.commit()
    finally:
        conn.close()
    audit = api.get(path_of(APP), "u-exam").json()["head"]["audit"]
    source_check = next(item for item in audit["comparisons"] if item["check"] == "hpml_source_rate_spread")
    assert source_check["status"] == "conflict"
    assert source_check["source"]["fact_id"] == fact.fact_id
    assert source_check["hpml"]["value"] == "1.251" and source_check["source"]["value"] == "1.250"
