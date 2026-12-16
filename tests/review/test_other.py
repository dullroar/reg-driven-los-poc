"""HMDA, RESPA and MLA projections retain scoped evidence and explicit limits."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from los.review import hmda, mla, respa
from los.review.snapshot import snapshot
from tests.review import test_hmda_mapping, test_mla_mapping, test_respa_mapping, test_trid_mapping


def test_hmda_locked_fig_changed_and_missing_are_not_filing(monkeypatch):
    rt, facts, locked, mortgage = test_hmda_mapping.sample(monkeypatch)
    trid, mortgage = test_hmda_mapping.scoped_inputs(mortgage, "ref-r")

    def run():
        return hmda.mortgage_case(rt, "a", "r", "ref-r", test_hmda_mapping.NOW, b"secret", trid, mortgage, None)

    case, evidence = run()
    assert case["case"]["action_taken"] == "originated"
    assert case["case"]["amount"] == 285000
    assert case["case"]["reported_rate_spread"] == Decimal("1.720")
    assert not {"filed", "submitted", "lar", "lei"} & case["case"].keys()
    proof = next(item for item in evidence if item["field"] == "/reported_rate_spread")
    assert proof["request_ref"] == "ref-r" and proof["meaning"] == "rate_spread"
    facts[("pricing_terms", "p", "apr")].collected_at = test_hmda_mapping.NOW.isoformat()
    assert "reported_rate_spread" not in run()[0]["case"]
    locked.clear()
    assert "reported_rate_spread" not in run()[0]["case"]
    assert all(item["field"] != "/reported_rate_spread" for item in run()[1])


def test_hmda_rejects_foreign_required_sources_and_omits_foreign_optional_brr(monkeypatch):
    rt, _, _, mortgage = test_hmda_mapping.sample(monkeypatch)
    trid, mortgage = test_hmda_mapping.scoped_inputs(mortgage, "ref-r")
    brr_proof = {**mortgage[1][0], "domain": "brr", "field": "/application_date", "request_ref": "ref-foreign"}
    brr = ({"case": {"application_date": "2027-03-01"}}, [brr_proof])

    def run(trid_source=trid, mortgage_source=mortgage):
        return hmda.mortgage_case(
            rt, "a", "r", "ref-r", test_hmda_mapping.NOW, b"secret", trid_source, mortgage_source, brr
        )

    result, proof = run()
    assert "application_date" not in result["case"]
    assert not any(item["field"] == "/application_date" for item in proof)
    brr_proof["request_ref"] = "ref-r"
    matching, proof = run()
    assert matching["case"]["application_date"] == "2027-03-01"
    assert any(item["field"] == "/application_date" for item in proof)
    foreign = deepcopy(mortgage)
    foreign[1][0]["request_ref"] = "ref-foreign"
    assert run(mortgage_source=foreign) is None
    foreign_subject = deepcopy(mortgage)
    foreign_subject[1][0]["subject_ref"] = "ref-foreign"
    assert run(mortgage_source=foreign_subject) is None
    future = deepcopy(mortgage)
    future[1][0]["recorded_at"] = (test_hmda_mapping.NOW + timedelta(seconds=1)).isoformat()
    assert run(mortgage_source=future) is None
    incomplete = deepcopy(mortgage)
    incomplete[1][:] = [item for item in incomplete[1] if item["field"] != "/apr"]
    assert run(mortgage_source=incomplete) is None
    unsupported = deepcopy(mortgage)
    unsupported[0]["case"]["secured_by_principal_dwelling"] = False
    assert run(mortgage_source=unsupported) is None
    missing_trid = (trid[0], [])
    assert run(trid_source=missing_trid) is None


def test_respa_supported_facts_without_inventing_counseling_or_referrals():
    trid_source, hpml_source = test_respa_mapping.sample()
    result, evidence = respa.mortgage_case(trid_source, hpml_source, "ref-r", test_respa_mapping.NOW, b"secret")
    assert result["case"]["application_date"] == "2027-03-06"
    assert result["case"]["property"] == {"residential": True}
    assert result["case"]["security"] == {"lien_position": "first"}
    assert not {"counseling", "referral_payments", "settlement_date", "lender"} & result["case"].keys()
    assert all(item["request_ref"] == "ref-r" for item in evidence)
    foreign = deepcopy(hpml_source)
    foreign[1][0]["request_ref"] = "ref-foreign"
    limited, proof = respa.mortgage_case(trid_source, foreign, "ref-r", test_respa_mapping.NOW, b"secret")
    assert limited["case"]["application_date"] == "2027-03-06"
    assert "property" not in limited["case"] and "security" not in limited["case"]
    assert all(item["request_ref"] == "ref-r" for item in proof)
    foreign_subject = deepcopy(hpml_source)
    foreign_subject[1][0]["subject_ref"] = "ref-foreign"
    assert (
        "property"
        not in respa.mortgage_case(trid_source, foreign_subject, "ref-r", test_respa_mapping.NOW, b"secret")[0]["case"]
    )
    future = deepcopy(hpml_source)
    future[1][0]["recorded_at"] = (test_respa_mapping.NOW + timedelta(seconds=1)).isoformat()
    assert (
        "property"
        not in respa.mortgage_case(trid_source, future, "ref-r", test_respa_mapping.NOW, b"secret")[0]["case"]
    )
    missing = deepcopy(trid_source)
    missing[1][:] = [item for item in missing[1] if item["field"] != "/closed_end"]
    assert respa.mortgage_case(missing, hpml_source, "ref-r", test_respa_mapping.NOW, b"secret") is None


def test_mla_wire_scope_never_claims_status_or_safe_harbor():
    trid_source, hpml_source = test_mla_mapping.inputs()
    slot, evidence = mla.mortgage_case(trid_source, hpml_source, test_mla_mapping.REF, test_mla_mapping.NOW, b"secret")
    assert slot["case"]["secured_by_dwelling"] is True
    assert not {"borrowers", "database_queries", "mapr", "safe_harbor", "charges"} & slot["case"].keys()
    assert all(item["request_ref"] == test_mla_mapping.REF for item in evidence)
    foreign = deepcopy(hpml_source)
    foreign[1][0]["request_ref"] = "ref-foreign"
    assert mla.mortgage_case(trid_source, foreign, test_mla_mapping.REF, test_mla_mapping.NOW, b"secret") is None
    missing = deepcopy(hpml_source)
    missing[1].pop()
    assert mla.mortgage_case(trid_source, missing, test_mla_mapping.REF, test_mla_mapping.NOW, b"secret") is None
    changed = deepcopy(hpml_source)
    changed[0]["case"]["units"] = 5
    assert mla.mortgage_case(trid_source, changed, test_mla_mapping.REF, test_mla_mapping.NOW, b"secret") is None


def test_local_mla_36_percent_addon_and_missing_evidence():
    from los.calc.mapr_draft import Charge, assess_mapr

    def run(payment, charges=(), *, complete=True):
        return assess_mapr(
            amount_advanced=Decimal("1000000"),
            payments=[Decimal(payment)],
            charges=charges,
            schedule_verified=True,
            charges_complete=complete,
        )

    assert run("1030000").status == "at_limit"
    assert run("1030000.40").status == "above"
    assert run("1030000", [Charge(Decimal("1"), "included_prepaid", "documented")]).status == "above"
    assert run("1030000", [Charge(Decimal("1"), "unknown", "documented")]).status == "review"
    assert run("1030000", complete=False).status == "review"


def test_local_mla_timing_does_not_turn_own_method_into_safe_harbor():
    from los.rules.mla_check_timing_draft import timing

    at = datetime(2027, 3, 1, 12, tzinfo=UTC)
    source = {
        "method": "dmdc",
        "record_preserved": True,
        "source_verified": True,
        "checked_at": at,
        "response_at": at,
        "initiation_at": at,
        "route": "initiation",
    }
    assert (
        timing({**source, "checked_at": at - timedelta(days=30), "response_at": at - timedelta(days=30)}) == "eligible"
    )
    assert (
        timing({**source, "checked_at": at - timedelta(days=31), "response_at": at - timedelta(days=31)})
        == "not_established"
    )
    assert timing({**source, "method": "own_method"}) == "not_a_safe_harbor_method"
    assert timing({**source, "source_verified": False}) == "not_established"


def test_unbooked_snapshot_has_no_filed_hmda_or_fictional_status(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    cases = {case["domain"]: case for case in request["cases"]}
    assert cases["brr"]["state"] == "ready"
    for name in ("hmda", "respa", "mla"):
        assert cases[name]["state"] != "ready" and "reason" in cases[name]
    assert "filed" not in str(request).lower() and "safe_harbor" not in str(request)


def test_snapshot_routes_respa_and_mla_and_limits_foreign_optional_source(seeded_rt, monkeypatch):
    from los.review import hpml, trid

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _, _ = test_trid_mapping.sample(monkeypatch)
    real_trid, real_respa = trid.timing_case, respa.mortgage_case

    def mapped_trid(_rt, _app, _request, ref, now, secret):
        return real_trid(fake, "a", "r", ref, now, secret)

    def mapped_hpml(_rt, _request, ref, now, secret):
        _, value = test_respa_mapping.sample()
        value[0].update(domain="hpml", state="ready")
        for evidence in value[1]:
            evidence["request_ref"] = evidence["subject_ref"] = ref
        return value

    monkeypatch.setattr(trid, "timing_case", mapped_trid)
    monkeypatch.setattr(hpml, "fixed_case", mapped_hpml)
    base = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_trid_mapping.NOW)
    slots = {item["domain"]: item for item in base["cases"]}
    assert slots["respa"]["case"]["property"] == {"residential": True}
    assert slots["mla"]["case"]["secured_by_dwelling"] is True
    assert "safe_harbor" not in slots["mla"]["case"] and "counseling" not in slots["respa"]["case"]

    def foreign(trid_source, hpml_source, ref, now, secret):
        entry, evidence = hpml_source
        changed = [
            {**item, "request_ref": "ref-other"} if item["field"] == "/lien_position" else item for item in evidence
        ]
        return real_respa(trid_source, (entry, changed), ref, now, secret)

    monkeypatch.setattr(respa, "mortgage_case", foreign)
    limited = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_trid_mapping.NOW)
    item = next(case for case in limited["cases"] if case["domain"] == "respa")
    assert item["state"] == "ready" and "property" not in item["case"] and "security" not in item["case"]
    assert item["case"]["application_date"] == "2027-03-06"


def test_fictional_mla_status_never_becomes_covered_or_safe_harbor(monkeypatch):
    from types import SimpleNamespace

    before = datetime(2027, 3, 1, 12, tzinfo=UTC)
    closing = datetime(2027, 3, 2, 12, tzinfo=UTC)

    def fact(value, identity):
        return SimpleNamespace(value=value, fact_id=identity, collected_at=before.isoformat())

    facts = {
        ("loan", "loan", "consummated_at"): fact(closing, 1),
        ("application_party", "link", "role"): fact("applicant", 2),
        ("application_party", "link", "liability"): fact("primary", 3),
        ("party", "person", "party_kind"): fact("individual", 4),
    }

    def query(sql, args):
        if "FROM loan " in sql:
            return SimpleNamespace(fetchall=lambda: [{"id": "loan"}])
        if "FROM application_party" in sql:
            return SimpleNamespace(fetchall=lambda: [{"id": "link", "party_id": "person"}])
        if "FROM document" in sql:
            return SimpleNamespace(fetchone=lambda: (1,))
        raise AssertionError(sql)

    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *key: facts.get(key)))
    check = SimpleNamespace(
        event_id=1,
        occurred_at=before,
        recorded_at=before,
        evidence_document_ids=("doc",),
        payload={"credit_request_id": "request", "party_id": "person", "method": "simulation", "result": "covered"},
    )
    close = SimpleNamespace(occurred_at=closing, recorded_at=closing)
    monkeypatch.setattr(mla, "events_of", lambda rt, app, kind: [close] if kind == "EV-16" else [check])

    def run():
        case = ({"domain": "mla", "state": "ready", "case": {}}, [])
        mla.bind_simulated_subjects(rt, "app", "request", "ref-request", test_mla_mapping.NOW, b"secret", case)
        return case

    slot, proof = run()
    assert len(slot["case"]["borrowers"]) == 1 and len(proof) == 1
    assert set(slot["case"]["borrowers"][0]) == {"id"}
    assert "covered" not in str(slot) and "safe_harbor" not in str(slot)
    check.payload["method"] = "dmdc"
    assert "borrowers" not in run()[0]["case"]
    check.payload["method"] = "simulation"
    check.payload["credit_request_id"] = "other-request"
    assert "borrowers" not in run()[0]["case"]


def test_local_referral_review_is_distinct_from_counseling_and_wire_facts():
    from los.deadlines.respa_referral import assess
    from tests.deadlines import test_respa_referral_draft as example

    referral, delivery = example.referral(), example.delivery()
    assert assess(referral, [delivery]).status == "met"
    assert assess(referral, [{**delivery, "communication_id": None}]).status == "review"
    assert assess(referral, [{**delivery, "request_id": "foreign"}]).status == "open"
    trid_source, hpml_source = test_respa_mapping.sample()
    wire = respa.mortgage_case(trid_source, hpml_source, "ref-r", test_respa_mapping.NOW, b"secret")[0]["case"]
    assert not {"counseling", "referral_payments", "affiliated_business_disclosure"} & wire.keys()


def test_hmda_snapshot_routes_locked_spread_and_holds_foreign_source(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, locked, mortgage = test_hmda_mapping.sample(monkeypatch)
    mapper = hmda.mortgage_case
    mode = "same"

    def selected(_rt, _app, _request, ref, _now, secret, _trid, _hpml, brr):
        trid_source, mortgage_source = test_hmda_mapping.scoped_inputs(mortgage, ref)
        if mode == "foreign":
            mortgage_source[1][0]["request_ref"] = "ref-other"
        return mapper(fake, "a", "r", ref, test_hmda_mapping.NOW, secret, trid_source, mortgage_source, brr)

    monkeypatch.setattr(hmda, "mortgage_case", selected)
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_hmda_mapping.NOW)
    case = next(item for item in request["cases"] if item["domain"] == "hmda")
    assert case["state"] == "ready" and case["case"]["reported_rate_spread"] == Decimal("1.720")
    assert "filed" not in case["case"] and "lar" not in case["case"]
    locked.clear()
    missing = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_hmda_mapping.NOW)
    assert "reported_rate_spread" not in next(item for item in missing["cases"] if item["domain"] == "hmda")["case"]
    mode = "foreign"
    withheld = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_hmda_mapping.NOW)
    assert next(item for item in withheld["cases"] if item["domain"] == "hmda")["state"] == "not_run"
    assert next(item for item in withheld["cases"] if item["domain"] == "brr")["state"] == "ready"


def test_local_d24_checked_policy_and_fictional_indicator_remain_separate(rt):
    from dataclasses import replace

    from los.rules.ar21_mla_coverage import mla_coverage
    from tests.rules.test_product_policy_rdd import matched, status_context

    ctx = matched(status_context(datetime(2027, 3, 3, tzinfo=UTC).date()), rt)
    ctx._source.simulated = True
    result = mla_coverage(ctx, "R")
    rows = [row for row in ctx.setting_reads if row.key.startswith("lender.d24.")]
    assert len(rows) == 5
    assert result.details.get("safe_harbor") != "established"
    original = ctx._source.setting

    def changed(key, day, **kwargs):
        row = original(key, day, **kwargs)
        return replace(row, value="unsupported") if key == "lender.d24.permitted_source" and row else row

    ctx._source.setting = changed
    result = mla_coverage(ctx, "R")
    assert result.details.get("policy_status") == "unavailable"
    assert result.details.get("safe_harbor") != "established"
    ctx._source.setting = lambda key, day, **kwargs: (
        None if key == "lender.d24.permitted_source" else original(key, day, **kwargs)
    )
    result = mla_coverage(ctx, "R")
    assert result.details.get("policy_status") == "unavailable"
    assert result.details.get("safe_harbor") != "established"
