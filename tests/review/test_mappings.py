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


def _mapper_fixture(name):
    """Reuse the independent synthetic records from each mapper's focused suite."""
    import runpy
    from pathlib import Path

    return runpy.run_path(str(Path(__file__).with_name(f"test_{name}_mapping.py")))


def test_ecoa_positive_and_withheld_mapping(monkeypatch):
    fixture = _mapper_fixture("ecoa")
    mapped, runtime = fixture["mapped"], fixture["runtime"]
    rt, facts = runtime()
    assert mapped(rt)[0]["case"]["decision_type"] == "denied"
    del facts[("credit_decision", "d", "decided_at")]
    assert mapped(rt) is None


def test_trid_positive_and_withheld_mapping(monkeypatch):
    fixture = _mapper_fixture("trid")
    mapped, sample = fixture["mapped"], fixture["sample"]
    rt, _, events, _ = sample(monkeypatch)
    assert mapped(rt)[0]["case"]["application_received_date"] == "2027-03-06"
    events["EV-02"].pop()
    assert mapped(rt) is None


def test_flood_positive_and_withheld_mapping(monkeypatch):
    fixture = _mapper_fixture("fzd")
    mapped, sample = fixture["mapped"], fixture["sample"]
    rt, facts, _ = sample(monkeypatch)
    assert mapped(rt)[0]["case"]["sfha"]["in_sfha"] is True
    facts[("flood_determination", "f", "structure_id")].value = "other"
    assert "sfha" not in mapped(rt)[0]["case"]


def test_limit_positive_and_withheld_mapping(monkeypatch):
    fixture = _mapper_fixture("llim")
    mapped, sample = fixture["mapped"], fixture["sample"]
    rt, _, dated, _ = sample(monkeypatch)
    assert mapped(rt)[0]["case"]["limit_base_as_of_date"] == "2027-02-28"
    dated.value = "2027-01-31"
    assert mapped(rt) is None


def test_eligibility_positive_and_withheld_mapping():
    fixture = _mapper_fixture("elig")
    mapped, sample = fixture["mapped"], fixture["sample"]
    rt, facts, _ = sample()
    assert mapped(rt)[0]["case"]["produces_agricultural_products"] is True
    del facts[("party", "p", "produces_agricultural_products")]
    assert "produces_agricultural_products" not in mapped(rt)[0]["case"]


def test_atr_positive_and_withheld_mapping():
    fixture = _mapper_fixture("atr")
    now, mortgage_case, samples = fixture["NOW"], fixture["mortgage_case"], fixture["samples"]
    trid, hpml = samples()
    assert mortgage_case(trid, hpml, "ref-r", now, b"secret")[0]["case"]["apr"] == Decimal("9")
    assert "apr" not in mortgage_case(trid, None, "ref-r", now, b"secret")[0]["case"]


def test_respa_positive_and_withheld_mapping():
    fixture = _mapper_fixture("respa")
    trid, hpml = fixture["sample"]()
    mapped, now = fixture["mortgage_case"], fixture["NOW"]
    assert mapped(trid, hpml, "ref-r", now, b"secret")[0]["case"]["primary_purpose"] == "consumer"
    del trid[0]["case"]["consumer_purpose"]
    assert "primary_purpose" not in mapped(trid, None, "ref-r", now, b"secret")[0]["case"]


def test_hpml_positive_and_changed_source_mapping(seeded_rt, monkeypatch, tmp_path):
    monkeypatch.delenv("RDD_REVIEW_PYTHON", raising=False)
    monkeypatch.delenv("RDD_REVIEW_ROOT", raising=False)
    fixture = _mapper_fixture("hpml")
    fixture["test_forecast_requires_the_selected_request_and_march_date"](seeded_rt)
    fixture["test_independent_apor_source_and_native_facts"](seeded_rt, monkeypatch, tmp_path)


def test_ybs_positive_and_changed_source_mapping(seeded_rt, monkeypatch):
    monkeypatch.delenv("RDD_REVIEW_PYTHON", raising=False)
    monkeypatch.delenv("RDD_REVIEW_ROOT", raising=False)
    fixture = _mapper_fixture("ybs")
    fixture["test_experience_requires_actual_loan_and_current_evidence"](seeded_rt, monkeypatch)


def test_fcra_positive_and_withheld_mapping():
    fixture = _mapper_fixture("fcra")
    ecoa, elig, trid = fixture["sample"]()
    mapped, now = fixture["action_case"], fixture["NOW"]
    assert mapped(ecoa, elig, trid, "ref-r", now, b"secret")[0]["case"]["action"] == "denied"
    assert "applicant_is_consumer" not in mapped(ecoa, None, None, "ref-r", now, b"secret")[0]["case"]


def test_esign_positive_and_withheld_mapping(monkeypatch):
    fixture = _mapper_fixture("esign")
    rt, trid, row, _ = fixture["sample"](monkeypatch)
    assert fixture["mapped"](rt, trid)[0]["case"]["consent"]["affirmative"] is True
    row["data_snapshot"] = '{"credit_request_id":"other"}'
    assert fixture["mapped"](rt, trid) is None
