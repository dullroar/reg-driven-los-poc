"""Manifest and real-snapshot coverage for all registered review domains.

Detailed positive, changed and missing source cases are in the corresponding
BRR snapshot, ECOA, TRID, FZD, HPML and YBS mapping test modules. A slot held
here is not evidence that its native mapper is complete.
"""

from decimal import Decimal

import pytest

from los.review.contract import DOMAINS, _request, _wire
from los.review.snapshot import snapshot


@pytest.fixture
def mapped_request(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    return snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")


@pytest.mark.parametrize("domain", DOMAINS)
def test_each_registered_domain_has_one_explicit_scoped_state(mapped_request, domain):
    assert len(mapped_request["cases"]) == len(DOMAINS) == 18
    entries = [entry for entry in mapped_request["cases"] if entry["domain"] == domain]
    assert len(entries) == 1
    if domain == "brr":
        assert entries[0]["state"] == "ready"
        assert entries[0]["case"]["requested_amount"] == Decimal("250000.00")
    else:
        assert entries[0] == {"domain": domain, "state": "not_run", "reason": "not_built"}


def test_manifest_request_validates_against_installed_wire(mapped_request):
    lock, docs, _ = _wire()
    _request(
        mapped_request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_brr_changed_and_missing_amounts_do_not_get_filled(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    original = seeded_rt.store.get
    item = original("credit_request", "s01-cr-1", "requested_amount")
    from dataclasses import replace

    changed = replace(item, value=Decimal("123456.78"))

    def run(value):
        monkeypatch.setattr(
            seeded_rt.store,
            "get",
            lambda entity, ident, name: (
                value
                if (entity, ident, name) == ("credit_request", "s01-cr-1", "requested_amount")
                else original(entity, ident, name)
            ),
        )
        return snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")

    altered = run(changed)
    case = next(entry["case"] for entry in altered["cases"] if entry["domain"] == "brr")
    assert case["requested_amount"] == Decimal("123456.78")
    missing = run(None)
    case = next(entry["case"] for entry in missing["cases"] if entry["domain"] == "brr")
    assert "requested_amount" not in case
    assert not any(e["domain"] == "brr" and e["field"] == "/requested_amount" for e in missing["evidence"])
    assert altered["input_digest"] != missing["input_digest"]
