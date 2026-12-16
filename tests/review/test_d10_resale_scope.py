"""Bounded HPML resale evidence uses the actual linked request and reviewed records."""

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from los.operations.documents import record_document
from los.operations.registry import Call
from los.review.hpml import _resale_evidence
from los.services.valuation import record_hpml_prior_sale_review

APP, REQUEST, COLLATERAL = "s01-app-1", "s01-cr-1", "s01-col-1"


def setup_review(rt, *, contract_date=date(2026, 10, 7), price=Decimal("275000.00")):
    alloc = rt.conn.execute("SELECT id FROM purpose_allocation WHERE credit_request_id=?", (REQUEST,)).fetchone()[0]
    for name, value in (("use_of_proceeds", "purchase_dwelling"), ("property_improved_or_acquired", COLLATERAL)):
        rt.store.set("purpose_allocation", alloc, name, value, source="staff_observed", collected_by="u-officer")
    for name, value in (
        ("seller_acquisition_date", date(2026, 9, 1)),
        ("contract_date", contract_date),
        ("seller_acquisition_price", Decimal("250000.00")),
        ("contract_price", price),
    ):
        rt.store.set("collateral", COLLATERAL, name, value, source="staff_observed", collected_by="u-officer")
    docs = [
        record_document(
            Call(
                rt=rt,
                user={"user_id": "u-officer"},
                body={"document_type": "other", "source": "Synthetic written source", "application_id": APP},
            )
        )["document_id"]
        for _ in range(2)
    ]
    reviewed = {
        "collateral_id": COLLATERAL,
        "sale_document_id": docs[0],
        "contract_document_id": docs[1],
        "rationale": "Synthetic source review",
        "written_sources_reviewed": True,
        "conflicting_information": False,
        "sale_price_is_actual": True,
    }
    record_hpml_prior_sale_review(rt, REQUEST, reviewed, by="u-uw1")
    return alloc, reviewed


def test_source_review_exact_scope_date_and_dollar_precision(seeded_rt):
    rt = seeded_rt
    alloc, reviewed = setup_review(rt)
    origin = SimpleNamespace(value=rt.clock.now(), fact_id=2**60)
    mapped = _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key")
    assert mapped is not None
    case, proof = mapped
    assert case == {
        "finances_acquisition": True,
        "seller_acquisition_date": "2026-09-01",
        "consumer_agreement_date": "2026-10-07",
        "seller_acquisition_price": 250000,
        "consumer_agreement_price": 275000,
        "prior_sale_source_documents": True,
    }
    assert len(proof) == len(case) and all(e["request_ref"] == "ref-request" for e in proof)
    assert _resale_evidence(rt, REQUEST, alloc, "s06-col-1", origin, "ref-request", b"synthetic-key") is None
    rt.store.set(
        "collateral",
        COLLATERAL,
        "contract_price",
        Decimal("275000.01"),
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Changed agreement",
    )
    assert _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key") is None
    rt.store.set(
        "collateral",
        COLLATERAL,
        "contract_price",
        Decimal("275001.00"),
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Changed agreement",
    )
    assert _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key") is None
    record_hpml_prior_sale_review(rt, REQUEST, reviewed, by="u-uw1")
    assert _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key") is not None
    rt.store.set(
        "collateral",
        COLLATERAL,
        "contract_date",
        date(2026, 10, 6),
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Changed date",
    )
    record_hpml_prior_sale_review(rt, REQUEST, reviewed, by="u-uw1")
    assert _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key") is None


def test_resale_october_8_uses_authenticated_continuity(seeded_rt):
    from los.suite_data import read_los_setting

    rt = seeded_rt
    alloc, _ = setup_review(rt, contract_date=date(2026, 10, 8))
    origin = SimpleNamespace(value=rt.clock.now(), fact_id=2**60)
    mapped = _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key")
    assert mapped is not None and mapped[0]["consumer_agreement_date"] == "2026-10-08"
    selected = read_los_setting(
        rt.conn,
        "hpml.resale_appraisal_conditions",
        date(2026, 10, 8),
        unit="none",
        selector="event_date",
        value_type="table",
    )
    assert selected is not None and selected.row_id.startswith("continuity-")
    assert selected.bundle_id == rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    assert selected.source and selected.extrapolation_method


@pytest.mark.parametrize(
    ("price", "native_second"), [("275000.00", "does_not_apply"), ("275000.01", "unable_to_determine")]
)
def test_full_scoped_hpml_case_and_pinned_native_resale(seeded_rt, monkeypatch, price, native_second):
    import os
    import subprocess
    from pathlib import Path

    from los.review import contract
    from los.review.snapshot import snapshot

    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    now = rt.clock.now()
    rt.conn.execute(
        "INSERT INTO pricing_terms (id,credit_request_id,created_at,created_by) VALUES (?,?,?,?)",
        ("d10-pricing", REQUEST, now.isoformat(), "u-officer"),
    )
    for name, value, source in (
        ("rate_type", "fixed", "staff_observed"),
        ("rate_set_date", date(2026, 10, 7), "staff_observed"),
        ("apr", Decimal("9.000"), "system_derived"),
    ):
        rt.store.set("pricing_terms", "d10-pricing", name, value, source=source, collected_by="u-officer")
    alloc, reviewed = setup_review(rt, price=Decimal(price))
    rt.conn.execute(
        "INSERT INTO loan (id,credit_request_id,created_at,created_by) VALUES (?,?,?,?)",
        ("d10-loan", REQUEST, now.isoformat(), "u-officer"),
    )
    rt.store.set("loan", "d10-loan", "consummated_at", now, source="staff_observed", collected_by="u-officer")
    rt.conn.execute(
        "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
        "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) "
        "VALUES (?, 'executed','250000','9','2057-03-01','2027-04-01','actual_365','monthly','1000','u-officer',?)",
        (REQUEST, now.isoformat()),
    )
    request = snapshot(rt, APP, REQUEST, "examiner")
    slot = next(item for item in request["cases"] if item["domain"] == "hpml")
    assert slot["state"] == "ready" and slot["case"]["second_appraisal"]["consumer_agreement_price"] == Decimal(
        Decimal(price)
    )
    lock, docs, _ = contract._wire()
    contract._request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
    root, python, revision = (
        os.environ.get(key) for key in ("RDD_D10_REVIEWER", "RDD_D10_REVIEWER_PYTHON", "RDD_D10_REVIEWER_REVISION")
    )
    if root and python and revision:
        assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == revision
        assert not subprocess.check_output(["git", "-C", root, "status", "--porcelain"], text=True).strip()
        assert (Path(root) / "suite.lock.json").read_bytes() == (
            Path(__file__).resolve().parents[2] / "suite.lock.json"
        ).read_bytes()
        child = """import json,sys
from compliance_common.review import dispatch
result=dispatch(sys.stdin.buffer.read())
row=next(x for x in result['domains'] if x['domain']=='hpml')
rules={r['rule_id']:r['outcome'] for r in row.get('decision',{}).get('rule_results',[])}
print(json.dumps({'state':row['state'],'reason':row.get('reason'),'rules':rules}))
"""

        def evaluate(value):
            result = subprocess.run(
                [python, "-c", child],
                cwd=root,
                input=contract.canonical(value),
                capture_output=True,
                check=True,
                timeout=30,
            )
            return contract.loads(result.stdout)

        answer = evaluate(request)
        assert answer["state"] == "evaluated"
        assert answer["rules"]["HPML-SCOPE"] == "applies"
        assert answer["rules"]["HPML-SPREAD"] == "applies"
        assert answer["rules"]["HPML-APPRAISAL-SECOND"] == native_second
    # Changed price invalidates the reviewed source versions, without changing the gate.
    rt.store.set(
        "collateral",
        COLLATERAL,
        "contract_price",
        Decimal("275002.00"),
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Changed agreement",
    )
    changed = snapshot(rt, APP, REQUEST, "examiner")
    changed_slot = next(item for item in changed["cases"] if item["domain"] == "hpml")
    assert "second_appraisal" not in changed_slot["case"]
    origin = rt.store.get("loan", "d10-loan", "consummated_at")
    assert _resale_evidence(rt, REQUEST, alloc, COLLATERAL, origin, "ref-request", b"synthetic-key") is None
