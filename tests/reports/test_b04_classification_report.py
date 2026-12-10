import json
import sqlite3
from types import SimpleNamespace

import pytest

from los.reports.classification import classification_report


def fixture(rows):
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE loan (id TEXT PRIMARY KEY, credit_request_id TEXT)")
    conn.execute("CREATE TABLE origination_snapshot (loan_id TEXT PRIMARY KEY, written_at TEXT, content TEXT)")
    for loan, request, amount, code, basis in rows:
        conn.execute("INSERT INTO loan VALUES (?, ?)", (loan, request))
        content = {
            "credit_request_id": request,
            "term_sets": {"booked": {"amount": amount}},
            "credit_requests": [
                {"id": request, "facts": {"business_activity_class": code, "classification_basis": basis}}
            ],
        }
        conn.execute(
            "INSERT INTO origination_snapshot VALUES (?, ?, ?)",
            (loan, "2027-03-01T09:00:00-06:00", json.dumps(content)),
        )
    codes = ("farm_operation", "processing_marketing", "other_identified")
    catalog = SimpleNamespace(codes=lambda name: [SimpleNamespace(code=code) for code in codes])
    return SimpleNamespace(conn=conn, catalog=catalog)


@pytest.mark.spec("041", "AT-45")
def test_classification_reconciles_immutable_booked_principal():
    basis = {
        "business_activity_class": {"code": "farm_operation", "source": "business plan", "effective_date": "2027-02-01"}
    }
    rt = fixture(
        [
            ("L1", "R1", "100000", "farm_operation", basis),
            (
                "L2",
                "R2",
                "200000",
                "processing_marketing",
                {"business_activity_class": {**basis["business_activity_class"], "code": "processing_marketing"}},
            ),
            ("L3", "R3", "50000", None, None),
        ]
    )
    report = classification_report(rt)
    assert report["total"] == "350000.00"
    assert report["classes"]["farm_operation"] == "100000.00"
    assert report["classes"]["processing_marketing"] == "200000.00"
    assert report["unclassified"] == "50000.00"
    assert report["reconciled"] is True


def test_classification_missing_amount_and_unsupported_basis_do_not_claim_completion():
    future = {"business_activity_class": {"code": "farm_operation", "source": "plan", "effective_date": "2028-01-01"}}
    rt = fixture([("L1", "R1", "15", "farm_operation", future), ("L2", "R2", None, "farm_operation", None)])
    report = classification_report(rt)
    assert report["unclassified"] == "15.00"
    assert report["missing_principal"] == ["L2"]
    assert report["reconciled"] is False


def test_classification_later_live_edits_do_not_change_snapshot_report():
    basis = {"business_activity_class": {"code": "farm_operation", "source": "plan", "effective_date": "2027-02-01"}}
    rt = fixture([("L1", "R1", "100000", "farm_operation", basis)])
    before = classification_report(rt)
    assert before["classes"]["farm_operation"] == "100000.00"
    rt.conn.execute("CREATE TABLE live_fact (request_id TEXT, activity TEXT, principal TEXT)")
    rt.conn.execute("INSERT INTO live_fact VALUES (?, ?, ?)", ("R1", "processing_marketing", "900000"))
    assert classification_report(rt) == before


def test_classification_mismatched_snapshot_scope_is_not_credited():
    basis = {"business_activity_class": {"code": "farm_operation", "source": "plan", "effective_date": "2027-02-01"}}
    rt = fixture([("L1", "R1", "100000", "farm_operation", basis)])
    row = rt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id = ?", ("L1",)).fetchone()
    content = json.loads(row["content"])
    content["credit_request_id"] = "OTHER"
    rt.conn.execute("UPDATE origination_snapshot SET content = ? WHERE loan_id = ?", (json.dumps(content), "L1"))
    report = classification_report(rt)
    assert report["missing_principal"] == ["L1"]
    assert report["reconciled"] is False


def test_classification_basis_must_identify_exact_code_and_local_day():
    basis = {"business_activity_class": {"code": "other_identified", "source": "plan", "effective_date": "2027-03-01"}}
    rt = fixture([("L1", "R1", "100", "farm_operation", basis)])
    assert classification_report(rt)["unclassified"] == "100.00"
    basis["business_activity_class"]["code"] = "farm_operation"
    row = rt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id=?", ("L1",)).fetchone()
    content = json.loads(row["content"])
    content["credit_requests"][0]["facts"]["classification_basis"] = basis
    rt.conn.execute(
        "UPDATE origination_snapshot SET content=?, written_at=? WHERE loan_id=?",
        (json.dumps(content), "2027-03-01T02:00:00+00:00", "L1"),
    )
    assert classification_report(rt)["unclassified"] == "100.00"


def test_classification_malformed_snapshot_never_claims_complete_reconciliation():
    rt = fixture([("L1", "R1", "100", None, None)])
    for raw in ("null", "[]", "{broken"):
        rt.conn.execute("UPDATE origination_snapshot SET content=? WHERE loan_id=?", (raw, "L1"))
        result = classification_report(rt)
        assert result["missing_principal"] == ["L1"]
        assert result["reconciled"] is False


def test_classification_non_list_requests_is_unclassified_without_crashing():
    rt = fixture([("L1", "R1", "100", "farm_operation", None)])
    content = json.loads(rt.conn.execute("SELECT content FROM origination_snapshot").fetchone()["content"])
    content["credit_requests"] = None
    rt.conn.execute("UPDATE origination_snapshot SET content=?", (json.dumps(content),))
    report = classification_report(rt)
    assert report["unclassified"] == "100.00"
    assert report["reconciled"] is True
