"""Exercise the opt-in 1.2 release and its independent VMI receipt scope."""

import copy
import os
from pathlib import Path

import pytest

from los.review import contract
from los.suite_data import verify_release


@pytest.fixture
def bundle(monkeypatch):
    path = os.environ.get("RDD_REVIEW_V12_BUNDLE")
    if not path:
        pytest.skip("set RDD_REVIEW_V12_BUNDLE to a verified Foundation 1.2 export")
    root = Path(path)
    lock = verify_release(
        root,
        expected_revision=os.environ["RDD_REVIEW_V12_REVISION"],
        expected_lock_sha256=os.environ["RDD_REVIEW_V12_LOCK_SHA256"],
    )
    assert lock["contract_version"] == "1.2"
    monkeypatch.setattr(contract, "ROOT", root)
    return root, lock


def test_12_roles_and_scoped_receipt(bundle):
    root, lock = bundle
    vectors = contract.loads((root / "suite_data/vectors/exchange-1.2.json").read_bytes())
    digests = []
    for role in ("examiner", "loan_officer"):
        pair = copy.deepcopy(vectors[role])
        request, response = pair["request"], pair["response"]
        for value in (request, response):
            value["bundle_digest"], value["config_digest"] = lock["bundle_id"], lock["config_sha256"]
        request["input_digest"] = contract.input_digest(request)
        response["input_digest"] = request["input_digest"]
        response["decision_digest"] = contract.decision_digest(response)

        def validate(req, res):
            return contract.validate_response(
                contract.canonical(res), req, expected_bundle=lock["bundle_id"], expected_config=lock["config_sha256"]
            )

        assert validate(request, response) == response
        digests.append(request["input_digest"])
        for mutation in (
            lambda r: next(c for c in r["cases"] if c["domain"] == "vmi")["supplement"].update(
                application_date="2026-10-08"
            ),
            lambda r: next(
                e for e in r["evidence"] if e["domain"] == "vmi" and e["field"].startswith("/supplement/")
            ).update(event="other"),
            lambda r: next(
                e for e in r["evidence"] if e["domain"] == "vmi" and e["field"].startswith("/supplement/")
            ).update(subject_ref="ref-wrong"),
            lambda r: next(
                e for e in r["evidence"] if e["domain"] == "vmi" and e["field"].startswith("/supplement/")
            ).update(source_type="derived"),
            lambda r: next(c for c in r["cases"] if c["domain"] == "vmi")["case"].update(monitoring={}),
        ):
            changed = copy.deepcopy(request)
            mutation(changed)
            changed["input_digest"] = contract.input_digest(changed)
            reply = copy.deepcopy(response)
            reply["input_digest"] = changed["input_digest"]
            reply["decision_digest"] = contract.decision_digest(reply)
            with pytest.raises(contract.ResponseError):
                validate(changed, reply)
    assert digests[0] == digests[1]


def test_actual_receipt_is_scoped_and_never_substituted_with_review():
    from datetime import datetime
    from types import SimpleNamespace
    from zoneinfo import ZoneInfo

    from los.review.snapshot import _vmi_receipt

    zone = ZoneInfo("America/Denver")
    recorded = "2026-10-07T12:00:00-06:00"
    fact = SimpleNamespace(value=datetime.fromisoformat(recorded), collected_at=recorded, fact_id="123")
    now = datetime.fromisoformat("2026-10-10T12:00:00-06:00")
    supplement, evidence = _vmi_receipt(fact, "ref-request", now, zone, b"test-key")
    assert supplement == {"application_date": "2026-10-07"}
    assert evidence["event"] == "receipt" and evidence["source_type"] == "record"
    assert evidence["subject_ref"] == evidence["request_ref"] == "ref-request"
    assert _vmi_receipt(None, "ref-request", now, zone, b"test-key") is None
    fact.collected_at = "2026-10-06T12:00:00-06:00"
    assert _vmi_receipt(fact, "ref-request", now, zone, b"test-key") is None
    fact.collected_at = "2026-10-11T12:00:00-06:00"
    assert _vmi_receipt(fact, "ref-request", now, zone, b"test-key") is None
