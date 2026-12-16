"""Flood mapping uses the one building and determination actually on file."""

import hashlib
import json
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

from los.review import fzd

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
ORIGIN = datetime(2027, 3, 8, 12, tzinfo=UTC)


def sample(monkeypatch):
    def fact(value, ident):
        return SimpleNamespace(value=value, fact_id=ident, collected_at="2027-03-02T12:00:00+00:00")

    facts = {
        ("loan", "l", "consummated_at"): fact(ORIGIN, 1),
        ("structure", "s", "structure_kind"): fact("building", 2),
        ("credit_request", "r", "term_months"): fact(360, 3),
        ("collateral_link", "link", "lien_position"): fact(1, 4),
        ("flood_determination", "f", "determination_date"): fact(date(2027, 3, 1), 5),
        ("flood_determination", "f", "in_sfha"): fact("Y", 6),
        ("flood_determination", "f", "structure_id"): fact("s", 7),
    }
    groups = {
        "term_set": [],
        "credit_request": [{"id": "r"}],
        "collateral_link": [{"id": "link", "collateral_id": "c"}],
        "loan": [{"id": "l"}],
        "structure": [{"id": "s"}],
        "flood_determination": [{"id": "f"}],
    }

    def query(sql, args):
        name = next(name for name in groups if "FROM " + name + " " in sql)
        return SimpleNamespace(fetchall=lambda: groups[name])

    monkeypatch.setattr(
        fzd, "events_of", lambda *args: [SimpleNamespace(event_id=10, occurred_at=ORIGIN, recorded_at=ORIGIN)]
    )
    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *key: facts.get(key)))
    return rt, facts, groups


def mapped(rt):
    return fzd.flood_case(rt, "a", "r", "ref-request", NOW, b"secret")


def test_recorded_flood_facts(monkeypatch):
    rt, _, _ = sample(monkeypatch)
    case, evidence = mapped(rt)
    assert case["case"] == {
        "transaction_type": "make",
        "transaction_date": "2027-03-08",
        "term_months": 360,
        "lien_position": "first",
        "collateral": {"structure": "building"},
        "determination": {"date": "2027-03-01"},
        "sfha": {"in_sfha": True},
    }
    assert len(evidence) == 7


def test_changed_scope_and_missing_do_not_invent_findings(monkeypatch):
    rt, facts, groups = sample(monkeypatch)
    facts[("flood_determination", "f", "determination_date")].value = date(2027, 3, 9)
    case, _ = mapped(rt)
    assert "sfha" not in case["case"] and "determination" not in case["case"]
    facts[("flood_determination", "f", "determination_date")].value = date(2027, 3, 1)
    facts[("flood_determination", "f", "structure_id")].value = "another"
    case, _ = mapped(rt)
    assert "sfha" not in case["case"] and "determination" not in case["case"]
    groups["structure"].append({"id": "second"})
    assert mapped(rt) is None


def test_notice_requires_matching_recorded_request_building_and_communication(monkeypatch):
    rt, _, groups = sample(monkeypatch)
    send = datetime(2027, 3, 2, 12, tzinfo=UTC)
    payload = {
        "notice_id": "N-06",
        "credit_request_id": "r",
        "communication_ids": ["comm"],
        "method": "in_person",
        "sent_at": send.isoformat(),
    }
    sent = SimpleNamespace(event_id=11, occurred_at=send, recorded_at=send, payload=payload)
    close = SimpleNamespace(event_id=10, occurred_at=ORIGIN, recorded_at=ORIGIN)
    monkeypatch.setattr(fzd, "events_of", lambda rt, app, kind: [sent] if kind == "notice_sent:N-06" else [close])
    content = "notice"
    row = {
        "template_id": "N-06",
        "is_copy": 0,
        "method": "in_person",
        "sent_at": send.isoformat(),
        "created_at": send.isoformat(),
        "content": content,
        "content_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "data_snapshot": json.dumps({"credit_request_id": "r", "flood_buildings": [{"structure_id": "s"}]}),
    }
    groups["communication"] = [row]
    case, proof = mapped(rt)
    assert case["case"]["notice"] == {"borrower_date": "2027-03-02"}
    assert any(item["field"] == "/notice/borrower_date" for item in proof)
    row["data_snapshot"] = json.dumps({"credit_request_id": "r", "flood_buildings": [{"structure_id": "other"}]})
    assert "notice" not in mapped(rt)[0]["case"]
    row["data_snapshot"] = json.dumps({"credit_request_id": "r", "flood_buildings": [{"structure_id": "s"}]})
    row["content_sha256"] = "broken"
    assert "notice" not in mapped(rt)[0]["case"]


def test_contents_allocation_requires_explicit_pledge_and_single_matching_active_policy(monkeypatch):
    rt, facts, groups = sample(monkeypatch)
    fact = lambda value, ident: SimpleNamespace(value=value, fact_id=ident, collected_at="2027-03-02T12:00:00+00:00")  # noqa: E731
    groups["insurance_policy"] = [{"id": "p"}]
    facts.update(
        {
            ("credit_request", "r", "flood_contents_collateral"): fact(
                {
                    "pledged": True,
                    "building_id": "s",
                    "reference": "contents schedule",
                    "nfip_limit": "100000.00",
                    "insurable_value": "80000.00",
                },
                11,
            ),
            ("insurance_policy", "p", "coverage_type"): fact("flood", 12),
            ("insurance_policy", "p", "policy_kind"): fact("nfip", 13),
            ("insurance_policy", "p", "flood_contents_building_id"): fact("s", 14),
            ("insurance_policy", "p", "contents_coverage"): fact("50000.00", 15),
            ("insurance_policy", "p", "building_coverage"): fact("250000.00", 18),
            ("insurance_policy", "p", "building_allocations"): fact({"s": "250000.00"}, 19),
            ("insurance_policy", "p", "effective_date"): fact(date(2027, 3, 1), 16),
            ("insurance_policy", "p", "expiry_date"): fact(date(2028, 3, 1), 17),
        }
    )
    case, evidence = mapped(rt)
    assert case["case"]["collateral"]["personal_property"] is True
    assert str(case["case"]["insurance"]["personal_property_coverage_amount"]) == "50000.00"
    assert str(case["case"]["insurance"]["coverage_amount"]) == "250000.00"
    assert str(case["case"]["insurance"]["personal_property_max_available_coverage"]) == "80000.00"
    assert any(item["field"] == "/insurance/personal_property_coverage_amount" for item in evidence)
    facts[("insurance_policy", "p", "contents_coverage")].value = "60000.00"
    assert str(mapped(rt)[0]["case"]["insurance"]["personal_property_coverage_amount"]) == "60000.00"
    facts[("insurance_policy", "p", "building_allocations")].value = {"s": "250000.01"}
    assert "coverage_amount" not in mapped(rt)[0]["case"]["insurance"]
    facts[("insurance_policy", "p", "flood_contents_building_id")].value = "other"
    assert "personal_property_coverage_amount" not in mapped(rt)[0]["case"]["insurance"]
    del facts[("credit_request", "r", "flood_contents_collateral")]
    case, _ = mapped(rt)
    assert "personal_property" not in case["case"]["collateral"] and "insurance" not in case["case"]


def test_flood_uses_dated_source_and_matching_policy_without_assuming_balance(monkeypatch):
    from los.deadlines import flood_duties

    rt, facts, groups = sample(monkeypatch)
    recorded = "2027-03-02T12:00:00+00:00"

    def fact(value, ident, when=recorded, **kwargs):
        return SimpleNamespace(value=value, fact_id=ident, collected_at=when, **kwargs)

    facts.update(
        {
            ("flood_determination", "f", "community_participates"): fact("Y", 20, "2027-03-01T18:00:00+00:00"),
            ("flood_determination", "f", "sfhdf_document_id"): fact("doc", 32),
            ("document", "doc", "document_type"): fact("flood_determination_form", 33),
            ("structure", "s", "residential_use"): fact("Y", 21),
            ("collateral", "c", "residential_units"): fact(1, 22),
            ("structure", "s", "insurable_value"): fact(Decimal("200000.00"), 23),
            ("credit_request", "r", "outstanding_principal_balance"): fact(
                Decimal("180000.00"), 24, as_of_date="2027-03-08"
            ),
            ("insurance_policy", "policy", "coverage_type"): fact("flood", 25),
            ("insurance_policy", "policy", "policy_kind"): fact("nfip", 26),
            ("insurance_policy", "policy", "effective_date"): fact(date(2027, 3, 1), 27),
            ("insurance_policy", "policy", "expiry_date"): fact(date(2028, 3, 1), 28),
            ("insurance_policy", "policy", "building_coverage"): fact(Decimal("200000.00"), 29),
        }
    )
    groups["insurance_policy"] = [{"id": "policy"}]
    selected = SimpleNamespace(bundle_id="bundle", row_id="nfip-row")
    monkeypatch.setattr(fzd, "_released_nfip_cap", lambda *args: (Decimal("250000"), selected, True))
    duty = SimpleNamespace(
        rule_id="DL-28", request_id="r", building_id="s", epoch_id=None, trigger=SimpleNamespace(event_id=30)
    )
    completion_duty = SimpleNamespace(
        rule_id="DL-26", request_id="r", building_id="s", epoch_id=None, trigger=SimpleNamespace(event_id=34)
    )
    monkeypatch.setattr(flood_duties, "active_duties", lambda *args: [duty, completion_duty])
    assessment = SimpleNamespace(state="met", evidence_event_id=31, fingerprint="fingerprint")
    monkeypatch.setattr(fzd, "assess", lambda *args, **kwargs: assessment)
    event = SimpleNamespace(
        event_id=31, occurred_at=datetime(2027, 3, 3, 12, tzinfo=UTC), recorded_at=datetime(2027, 3, 3, 12, tzinfo=UTC)
    )
    closing = SimpleNamespace(event_id=10, occurred_at=ORIGIN, recorded_at=ORIGIN)
    completion = SimpleNamespace(
        event_id=35,
        occurred_at=datetime(2027, 3, 3, 12, tzinfo=UTC),
        recorded_at=datetime(2027, 3, 3, 12, tzinfo=UTC),
        evidence_document_ids=("doc",),
        payload={
            "credit_request_id": "r",
            "deadline_rule_id": "DL-26",
            "subject_id": "r",
            "physical_building_id": "s",
            "flood_determination_id": "f",
            "trigger_event_id": 34,
            "evidence_document_id": "doc",
            "sfhdf_fact_id": 32,
            "zone_fact_id": 6,
            "structure_fact_id": 7,
            "document_type_fact_id": 33,
        },
    )
    monkeypatch.setattr(
        fzd,
        "events_of",
        lambda rt, app, kind: (
            [event]
            if kind == "flood_insurance_in_force"
            else [closing]
            if kind == "EV-16"
            else [completion]
            if kind == "flood_determination_completed"
            else []
        ),
    )
    case, _ = mapped(rt)
    assert case["case"]["sfha"]["flood_insurance_available"] is True
    assert case["case"]["determination"]["completed"] is True
    assert case["case"]["insurance"] == {
        "max_available_coverage": Decimal("200000.00"),
        "type": "nfip",
        "effective_date": "2027-03-01",
        "expiration_date": "2028-03-01",
        "coverage_amount": Decimal("200000.00"),
        "in_force": True,
    }
    assert "loan_balance" not in case["case"] and "standard_form_used" not in case["case"]["determination"]
    assessment.state = "open"
    assert "in_force" not in mapped(rt)[0]["case"]["insurance"]
    facts[("document", "doc", "document_type")].fact_id = 999
    assert "completed" not in mapped(rt)[0]["case"]["determination"]
    facts[("flood_determination", "f", "community_participates")].collected_at = recorded
    assert "flood_insurance_available" not in mapped(rt)[0]["case"]["sfha"]
    assert "insurance" not in mapped(rt)[0]["case"]


def test_snapshot_wire_accepts_flood_evidence(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _ = sample(monkeypatch)
    mapper = fzd.flood_case
    monkeypatch.setattr(fzd, "flood_case", lambda rt, app, req, ref, now, key: mapper(fake, "a", "r", ref, now, key))
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_released_nfip_maximum_requires_marked_march_projection(seeded_rt, monkeypatch):
    from los.review.hpml import MARCH_FIXTURE_REQUEST

    lookup = fzd.read_los_setting

    def without_continuity(*args, **kwargs):
        row = lookup(*args, **kwargs)
        return None if row is not None and row.row_id == "continuity-nfip-maxima-snapshot" else row

    monkeypatch.setattr(fzd, "read_los_setting", without_continuity)

    assert fzd._released_nfip_cap(seeded_rt, "s01-cr-1", date(2027, 3, 11), 1) is None
    dated = fzd._released_nfip_cap(seeded_rt, "s01-cr-1", date(2026, 12, 10), 1)
    assert dated is not None and dated[0] == Decimal("250000") and dated[2] is False
    seeded_rt.conn.execute("INSERT INTO app_setting (key,value) VALUES (?,?)", (MARCH_FIXTURE_REQUEST, "s01-cr-1"))
    synthetic = fzd._released_nfip_cap(seeded_rt, "s01-cr-1", date(2027, 3, 11), 1)
    assert synthetic is not None and synthetic[0] == Decimal("250000") and synthetic[2] is True
    assert fzd._released_nfip_cap(seeded_rt, "another", date(2027, 3, 11), 1) is None
    assert fzd._released_nfip_cap(seeded_rt, "s01-cr-1", date(2027, 4, 1), 1) is None


def test_released_nfip_maximum_uses_ordinary_march_continuity(seeded_rt):
    result = fzd._released_nfip_cap(seeded_rt, "s01-cr-1", date(2027, 3, 11), 1)
    assert result is not None
    amount, source, synthetic = result
    assert amount == Decimal("250000") and synthetic is False
    assert source.row_id == "continuity-nfip-maxima-snapshot"
    assert (
        source.bundle_id == seeded_rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    )
    assert source.source and source.extrapolation_method
