"""Optional 1.3 county receipts must share one dated, request-scoped source."""

import copy
from decimal import Decimal
from pathlib import Path

import pytest

from los.review.contract import ResponseError, _request, _wire, input_digest, loads

ROOT = Path(__file__).resolve().parents[2]


def selected():
    lock, docs, _ = _wire()
    if lock["contract_version"] != "1.3":
        pytest.skip("the optional 1.3 release is not installed")
    request = loads((ROOT / "suite_data/vectors/exchange-1.3.json").read_bytes())["examiner"]["request"]
    request.update(bundle_digest=lock["bundle_id"], config_digest=lock["config_sha256"])
    request["input_digest"] = input_digest(request)
    schemas = (
        docs["contracts/request-1.3.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
        docs["contracts/vmi-evidence-1.2.schema.json"],
        docs["contracts/hpml-limit-evidence-1.3.schema.json"],
    )
    return lock, schemas, request


def test_reviewed_county_receipt_binding_accepts_matching_sources():
    lock, schemas, request = selected()
    _request(request, lock, *schemas)


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "subject",
        "source",
        "version",
        "effective",
        "recorded",
        "event",
        "unit",
        "purpose",
        "lien",
        "units",
        "amount",
    ],
)
def test_reviewed_county_receipt_binding_rejects_mutations(mutation):
    lock, schemas, request = selected()
    request = copy.deepcopy(request)
    row = next(
        item
        for item in request["evidence"]
        if item["domain"] == "hpml" and item["field"] == "/supplement/property_county_fips"
    )
    hpml = next(item["case"] for item in request["cases"] if item["domain"] == "hpml")
    if mutation == "missing":
        request["evidence"].remove(row)
    elif mutation in {"subject", "source", "version"}:
        row[{"subject": "subject_ref", "source": "source_ref", "version": "source_version"}[mutation]] = "ref-other"
    elif mutation == "effective":
        row["effective_at"] = "2026-10-08T18:00:00Z"
    elif mutation == "recorded":
        row["recorded_at"] = "2026-10-08T18:00:00Z"
    elif mutation == "event":
        row["event"] = "other"
    elif mutation == "unit":
        row["unit"] = "count"
    elif mutation == "purpose":
        row["purpose"] = "business"
    elif mutation == "lien":
        hpml["lien_position"] = "subordinate"
    elif mutation == "units":
        hpml["units"] = 5
    else:
        hpml["applicable_conforming_limit"] = Decimal("1000000.01")
    request["input_digest"] = input_digest(request)
    with pytest.raises(ResponseError):
        _request(request, lock, *schemas)
