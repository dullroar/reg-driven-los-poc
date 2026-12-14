"""VMI receives scoped dwelling facts, never monitoring answers."""

import copy
from datetime import UTC, datetime
from pathlib import Path

import pytest

from los.review.contract import DOMAINS, _request, _wire, input_digest, loads
from los.review.vmi import dwelling_case

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2027, 3, 3, 18, tzinfo=UTC)
REF = "ref-request"


def evidence(domain, field, *, event="other", unit="none"):
    return {
        "domain": domain,
        "field": field,
        "subject_ref": REF,
        "request_ref": REF,
        "source_type": "derived",
        "source_ref": "ref-source",
        "source_version": "ref-version",
        "effective_at": NOW.isoformat(),
        "recorded_at": NOW.isoformat(),
        "event": event,
        "purpose": "other",
        "meaning": "other",
        "unit": unit,
    }


def inputs():
    mla = (
        {
            "domain": "mla",
            "state": "ready",
            "case": {"case_id": REF, "review_date": "2027-03-03", "secured_by_dwelling": True},
        },
        [
            evidence("mla", "/case_id"),
            evidence("mla", "/review_date", event="review", unit="date"),
            evidence("mla", "/secured_by_dwelling"),
        ],
    )
    hpml = (
        {"domain": "hpml", "state": "ready", "case": {"secured_by_principal_dwelling": True, "units": 1}},
        [evidence("hpml", "/secured_by_principal_dwelling"), evidence("hpml", "/units", unit="count")],
    )
    return mla, hpml


def test_safe_partial_case_is_wire_valid_and_keeps_application_date_unknown():
    mla, hpml = inputs()
    slot, proof = dwelling_case(mla, hpml, REF, NOW)
    assert slot["case"] == {
        "case_id": REF,
        "evaluation_date": "2027-03-03",
        "secured_by_dwelling": True,
        "principal_residence": True,
        "dwelling_units": 1,
    }
    assert {item["field"] for item in proof} == {
        "/case_id",
        "/evaluation_date",
        "/secured_by_dwelling",
        "/principal_residence",
        "/dwelling_units",
    }
    assert (
        not {"application_date", "monitoring", "applicant_natural_person", "primarily_purchase_or_refinance"}
        & slot["case"].keys()
    )
    lock, docs, _ = _wire()
    request = loads((ROOT / "suite_data/vectors/exchange-1.1.json").read_bytes())["examiner"]["request"]
    request["bundle_digest"], request["config_digest"] = lock["bundle_id"], lock["config_sha256"]
    request["cases"][DOMAINS.index("vmi")] = slot
    request["evidence"] += proof
    request["input_digest"] = input_digest(request)
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


@pytest.mark.parametrize(
    "mutation",
    [
        "no_mla",
        "no_hpml",
        "wrong_request",
        "missing",
        "duplicate",
        "future",
        "reversed",
        "units",
        "clock",
        "other_domain",
    ],
)
def test_missing_different_scope_and_invalid_sources_hold(mutation):
    mla, hpml = copy.deepcopy(inputs())
    if mutation == "no_mla":
        mla = None
    elif mutation == "no_hpml":
        hpml = None
    elif mutation == "wrong_request":
        hpml[1][0]["request_ref"] = "ref-other"
    elif mutation == "missing":
        hpml[1].pop()
    elif mutation == "duplicate":
        hpml[1].append(copy.deepcopy(hpml[1][0]))
    elif mutation == "future":
        hpml[1][0]["recorded_at"] = "2027-03-04T18:00:00+00:00"
    elif mutation == "reversed":
        hpml[1][0]["recorded_at"] = "2027-03-02T18:00:00+00:00"
    elif mutation == "units":
        hpml[0]["case"]["units"] = 5
    elif mutation == "clock":
        mla[0]["case"]["review_date"] = "2027-03-02"
    else:
        mla[0]["domain"] = "other"
    assert dwelling_case(mla, hpml, REF, NOW) is None
