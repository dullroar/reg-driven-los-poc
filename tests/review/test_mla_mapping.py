"""MLA mortgage exclusion uses only scoped dwelling evidence."""

import copy
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from los.review.contract import DOMAINS, _request, _wire, input_digest, loads
from los.review.mla import mortgage_case

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2027, 3, 3, 18, tzinfo=UTC)
REF = "ref-request"


def proof(domain, field, *, event="other", unit="none"):
    return {
        "domain": domain,
        "field": field,
        "subject_ref": REF,
        "request_ref": REF,
        "source_type": "record",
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
    trid = (
        {
            "domain": "trid",
            "state": "ready",
            "case": {"review_date": "2027-03-03", "secured_by_real_property_or_cooperative_unit": True},
        },
        [
            proof("trid", "/review_date", event="review", unit="date"),
            proof("trid", "/secured_by_real_property_or_cooperative_unit"),
        ],
    )
    hpml = (
        {
            "domain": "hpml",
            "state": "ready",
            "case": {"secured_by_principal_dwelling": True, "units": 1, "lien_position": "first"},
        },
        [
            proof("hpml", "/secured_by_principal_dwelling"),
            proof("hpml", "/units", unit="count"),
            proof("hpml", "/lien_position"),
        ],
    )
    return trid, hpml


def test_only_secured_dwelling_and_safe_identity_cross_wire():
    trid, hpml = inputs()
    slot, evidence = mortgage_case(trid, hpml, REF, NOW, b"synthetic-only")
    assert slot == {
        "domain": "mla",
        "state": "ready",
        "case": {"case_id": REF, "review_date": "2027-03-03", "secured_by_dwelling": True},
    }
    assert {e["field"] for e in evidence} == {"/case_id", "/review_date", "/secured_by_dwelling"}
    assert all(e["subject_ref"] == e["request_ref"] == REF for e in evidence)
    assert not {"borrowers", "database_queries", "mapr", "charges", "obligation_date"} & slot["case"].keys()
    lock, docs, _ = _wire()
    request = loads((ROOT / "suite_data/vectors/exchange-1.1.json").read_bytes())["examiner"]["request"]
    request["bundle_digest"], request["config_digest"] = lock["bundle_id"], lock["config_sha256"]
    request["cases"][DOMAINS.index("mla")] = slot
    request["evidence"] += evidence
    request["input_digest"] = input_digest(request)
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_simulated_person_binding_requires_all_primary_checks_and_never_maps_status(monkeypatch):
    from los.review import mla

    at = datetime(2027, 3, 1, 12, tzinfo=UTC)
    closing = datetime(2027, 3, 2, 12, tzinfo=UTC)

    def fact(value, ident):
        return SimpleNamespace(value=value, fact_id=ident, collected_at=at.isoformat())

    facts = {("loan", "loan", "consummated_at"): fact(closing, 1)}
    links = []
    for n in (1, 2):
        links.append({"id": f"link{n}", "party_id": f"person{n}"})
        facts[("application_party", f"link{n}", "role")] = fact("applicant", n + 1)
        facts[("application_party", f"link{n}", "liability")] = fact("primary", n + 3)
        facts[("party", f"person{n}", "party_kind")] = fact("individual", n + 5)

    def query(sql, args):
        if "FROM loan " in sql:
            return SimpleNamespace(fetchall=lambda: [{"id": "loan"}])
        if "FROM application_party" in sql:
            return SimpleNamespace(fetchall=lambda: links)
        if "FROM document" in sql:
            return SimpleNamespace(fetchone=lambda: (1,))
        raise AssertionError(sql)

    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *args: facts.get(args)))
    checks = [
        SimpleNamespace(
            event_id=10 + n,
            occurred_at=at,
            recorded_at=at,
            evidence_document_ids=("document",),
            payload={
                "credit_request_id": "request",
                "party_id": f"person{n}",
                "method": "simulation",
                "result": "covered",
            },
        )
        for n in (1, 2)
    ]
    monkeypatch.setattr(
        mla,
        "events_of",
        lambda rt, app, kind: (
            [SimpleNamespace(occurred_at=closing, recorded_at=closing)] if kind == "EV-16" else checks
        ),
    )

    def run():
        result = ({"domain": "mla", "state": "ready", "case": {}}, [])
        mla.bind_simulated_subjects(rt, "app", "request", REF, NOW, b"secret", result)
        return result

    slot, evidence = run()
    assert len(slot["case"]["borrowers"]) == 2 and len(evidence) == 2
    assert [item["subject_ref"] for item in evidence] == [item["id"] for item in slot["case"]["borrowers"]]
    assert all(set(item) == {"id"} and item["id"].startswith("ref-") for item in slot["case"]["borrowers"])
    assert "person1" not in str(slot) and "covered" not in str(slot)
    checks.pop()
    assert "borrowers" not in run()[0]["case"]
    checks.append(
        SimpleNamespace(
            event_id=12,
            occurred_at=at,
            recorded_at=at,
            evidence_document_ids=("document",),
            payload={"credit_request_id": "request", "party_id": "person2", "method": "dmdc", "result": "covered"},
        )
    )
    assert "borrowers" not in run()[0]["case"]


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_trid",
        "missing_hpml",
        "five_units",
        "unknown_units",
        "no_lien",
        "not_secured",
        "wrong_request",
        "missing_proof",
        "duplicate_proof",
        "future",
        "wrong_review_date",
        "reversed_times",
    ],
)
def test_missing_conflicting_or_wrong_scope_evidence_is_held(mutation):
    trid, hpml = copy.deepcopy(inputs())
    if mutation == "missing_trid":
        trid = None
    elif mutation == "missing_hpml":
        hpml = None
    elif mutation == "five_units":
        hpml[0]["case"]["units"] = 5
    elif mutation == "unknown_units":
        hpml[0]["case"].pop("units")
    elif mutation == "no_lien":
        hpml[0]["case"].pop("lien_position")
    elif mutation == "not_secured":
        trid[0]["case"]["secured_by_real_property_or_cooperative_unit"] = False
    elif mutation == "wrong_request":
        hpml[1][0]["request_ref"] = "ref-different"
    elif mutation == "missing_proof":
        hpml[1].pop()
    elif mutation == "duplicate_proof":
        hpml[1].append(copy.deepcopy(hpml[1][0]))
    elif mutation == "future":
        hpml[1][0]["recorded_at"] = "2027-03-04T18:00:00+00:00"
    elif mutation == "wrong_review_date":
        trid[0]["case"]["review_date"] = "2027-03-02"
    else:
        hpml[1][0]["recorded_at"] = "2027-03-02T18:00:00+00:00"
    assert mortgage_case(trid, hpml, REF, NOW, b"synthetic-only") is None
