"""Scoped mortgage facts and their evidence against independent release vectors."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from los.review import atr, hpml, trid
from los.review.snapshot import snapshot
from tests.review import test_atr_mapping, test_trid_mapping


@pytest.mark.parametrize(
    ("day", "table", "rate"),
    [
        (date(2026, 10, 7), "2026-10-05", Decimal("7.370")),
        (date(2026, 12, 10), "2026-12-07", Decimal("7.280")),
    ],
)
def test_public_hpml_probes_are_distinct_and_unavailable_outside_recorded_dates(day, table, rate):
    cutoff = datetime(2027, 3, 3, tzinfo=UTC)
    selected = hpml._benchmark(day, cutoff)
    assert selected["table_date"] == table
    assert Decimal(selected["apor"]) == rate
    assert selected["request"]["lockInDate"] == day.isoformat()
    assert hpml._benchmark(day, datetime(2026, 12, 13, tzinfo=UTC)) is None
    assert hpml._benchmark(date(2028, 1, 1), cutoff) is None


def test_trid_complete_changed_and_missing_receipt_are_separate(monkeypatch):
    source, facts, events, notice = test_trid_mapping.sample(monkeypatch)
    complete, proof = trid.timing_case(source, "a", "r", "ref-r", test_trid_mapping.NOW, b"secret")
    case = complete["case"]
    assert case["application_received_date"] == "2027-03-06"
    assert case["loan_estimate"]["delivery_date"] == "2027-03-05"
    assert case["loan_estimate"]["receipt_date"] == "2027-03-06"
    assert next(x for x in proof if x["field"] == "/application_received_date")["event"] == "receipt"
    assert all(x["request_ref"] == "ref-r" and x["source_version"].startswith("ref-") for x in proof)
    notice["data_snapshot"] = '{"credit_request_id":"foreign-request"}'
    changed, _ = trid.timing_case(source, "a", "r", "ref-r", test_trid_mapping.NOW, b"secret")
    assert "loan_estimate" not in changed["case"]
    events["EV-02"].pop()
    assert trid.timing_case(source, "a", "r", "ref-r", test_trid_mapping.NOW, b"secret") is None
    assert facts[("credit_request", "r", "credit_form")].value == "closed_end"


def test_atr_reuses_supported_facts_and_never_invents_qm():
    trid_case, hpml_case = test_atr_mapping.samples()
    result, evidence = atr.mortgage_case(trid_case, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret")
    assert result["case"]["primary_purpose"] == "consumer"
    assert result["case"]["secured_by_dwelling"] is True
    assert (result["case"]["apr"], result["case"]["apor"]) == (Decimal("9"), Decimal("7.28"))
    assert all(x["request_ref"] == "ref-r" for x in evidence)
    assert "qm_designation" not in result["case"]
    assert "payment" not in result["case"] and "simultaneous_loan" not in result["case"]
    changed, _ = atr.mortgage_case(trid_case, None, "ref-r", test_atr_mapping.NOW, b"secret")
    assert "apr" not in changed["case"] and "apor" not in changed["case"]
    assert atr.mortgage_case(None, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret") is None


def test_pending_snapshot_does_not_invent_mortgage_events(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    cases = {case["domain"]: case for case in request["cases"]}
    assert cases["brr"]["state"] == "ready"
    for key in ("hpml", "atr", "trid"):
        assert cases[key]["state"] != "ready"
        assert "reason" in cases[key]
    assert not any(x["domain"] in {"trid", "hpml", "atr"} for x in request["evidence"])


def test_atr_rejects_mixed_or_missing_source_proofs_without_losing_trid():
    trid_case, hpml_case = test_atr_mapping.samples()
    hpml_case[1][1]["request_ref"] = "ref-foreign"
    result, proof = atr.mortgage_case(trid_case, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret")
    assert result["case"]["primary_purpose"] == "consumer"
    assert "apr" not in result["case"] and "secured_by_dwelling" not in result["case"]
    assert all(item["request_ref"] == "ref-r" for item in proof)
    trid_case, wrong_domain = test_atr_mapping.samples()
    wrong_domain[1][0]["domain"] = "ecoa"
    limited, _ = atr.mortgage_case(trid_case, wrong_domain, "ref-r", test_atr_mapping.NOW, b"secret")
    assert "secured_by_dwelling" not in limited["case"]
    trid_case[1][0]["request_ref"] = "ref-foreign"
    assert atr.mortgage_case(trid_case, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret") is None
    trid_case, hpml_case = test_atr_mapping.samples()
    trid_case[1][:] = [item for item in trid_case[1] if item["field"] != "/closed_end"]
    assert atr.mortgage_case(trid_case, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret") is None
    trid_case, hpml_case = test_atr_mapping.samples()
    del trid_case[0]["case"]["consummation_date"]
    assert atr.mortgage_case(trid_case, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret") is None
    trid_case, hpml_case = test_atr_mapping.samples()
    hpml_case[1][:] = [item for item in hpml_case[1] if item["field"] != "/apr"]
    result, _ = atr.mortgage_case(trid_case, hpml_case, "ref-r", test_atr_mapping.NOW, b"secret")
    assert "apr" not in result["case"] and "apor" not in result["case"]


def test_atr_foreign_optional_evidence_is_limited_on_snapshot_route(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _, _ = test_trid_mapping.sample(monkeypatch)
    trid_mapper = trid.timing_case

    def trid_case(_rt, _app, _request, ref, now, secret):
        return trid_mapper(fake, "a", "r", ref, now, secret)

    def hpml_case(_rt, _request, ref, now, secret):
        _, item = test_atr_mapping.samples()
        for evidence in item[1]:
            evidence["request_ref"] = ref
            evidence["subject_ref"] = ref
        return item

    mapper = atr.mortgage_case

    def mixed(trid_value, hpml_value, ref, now, secret):
        entry, evidence = hpml_value
        altered = [{**item, "request_ref": "ref-other"} if item["field"] == "/apr" else item for item in evidence]
        return mapper(trid_value, (entry, altered), ref, now, secret)

    monkeypatch.setattr(trid, "timing_case", trid_case)
    monkeypatch.setattr(hpml, "fixed_case", hpml_case)
    monkeypatch.setattr(atr, "mortgage_case", mixed)
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_trid_mapping.NOW)
    result = next(case for case in request["cases"] if case["domain"] == "atr")
    assert result["state"] == "ready" and result["case"]["primary_purpose"] == "consumer"
    assert "apr" not in result["case"] and "apor" not in result["case"]
    assert not any(item["domain"] == "atr" and item["field"] in {"/apr", "/apor"} for item in request["evidence"])


@pytest.mark.parametrize(
    ("rate_date", "expected_apor", "table_date"),
    [
        (date(2026, 10, 7), Decimal("7.370"), "2026-10-05"),
        (date(2026, 12, 10), Decimal("7.280"), "2026-12-07"),
    ],
)
def test_hpml_normal_snapshot_reads_both_probes_and_withholds_unknown_date(
    seeded_rt, monkeypatch, rate_date, expected_apor, table_date
):
    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    now = rt.clock.now()
    rt.conn.execute(
        "INSERT INTO pricing_terms (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("mortgage-price", "s01-cr-1", now.isoformat(), "u-officer"),
    )
    for field, value, source in (
        ("rate_type", "fixed", "staff_observed"),
        ("rate_set_date", rate_date, "staff_observed"),
        ("apr", Decimal("9.000"), "system_derived"),
    ):
        rt.store.set("pricing_terms", "mortgage-price", field, value, source=source, collected_by="u-officer")
    rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("mortgage-loan", "s01-cr-1", now.isoformat(), "u-officer"),
    )
    rt.store.set("loan", "mortgage-loan", "consummated_at", now, source="staff_observed", collected_by="u-officer")
    rt.conn.execute(
        "INSERT INTO term_set (credit_request_id, stage, amount, rate, maturity_date, first_payment_date, "
        "accrual_basis, payment_frequency, payment_amount, recorded_by, recorded_at) "
        "VALUES (?, 'executed', '250000', '9', '2057-03-01', '2027-04-01', 'actual_365', "
        "'monthly', '1000', 'u-officer', ?)",
        ("s01-cr-1", now.isoformat()),
    )
    original = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    case = next(item for item in original["cases"] if item["domain"] == "hpml")
    assert case["state"] == "ready"
    assert case["case"]["apor"] == expected_apor
    assert case["case"]["apor_reference"]["table_date"] == table_date
    assert case["case"]["principal_obligation"] == Decimal("250000")
    proof = next(item for item in original["evidence"] if item["domain"] == "hpml" and item["field"] == "/apr")
    assert proof["request_ref"] == original["request_ref"] and proof["source_version"].startswith("ref-")
    rt.store.set(
        "pricing_terms",
        "mortgage-price",
        "apr",
        Decimal("9.100"),
        source="system_derived",
        collected_by="u-officer",
        change_reason="Synthetic price change",
    )
    changed = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    changed_proof = next(item for item in changed["evidence"] if item["domain"] == "hpml" and item["field"] == "/apr")
    assert next(item for item in changed["cases"] if item["domain"] == "hpml")["case"]["apr"] == Decimal("9.100")
    assert changed_proof["source_version"] != proof["source_version"]
    rt.store.set(
        "pricing_terms",
        "mortgage-price",
        "rate_set_date",
        date(2027, 3, 1),
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Unobserved date",
    )
    held = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    assert next(item for item in held["cases"] if item["domain"] == "hpml") == {
        "domain": "hpml",
        "state": "not_run",
        "reason": "not_built",
    }


def test_local_annual_adjustments_have_independent_dates_and_no_unknown_year(rt):
    from los.suite_data import read_los_setting

    def select(key, day, unit, selector, value_type):
        return read_los_setting(rt.conn, key, day, unit=unit, selector=selector, value_type=value_type)

    appraisal = "hpml.appraisal.small_loan_exemption"
    assert select(appraisal, date(2026, 12, 31), "USD", "consummation_date", "decimal").value == Decimal("34200")
    assert select(appraisal, date(2027, 1, 1), "USD", "consummation_date", "decimal").value == Decimal("35500")
    assert select(appraisal, date(2028, 1, 1), "USD", "consummation_date", "decimal") is None
    annual = "atr.qm.annual_amounts"
    tiers = "atr.qm.points_fees_tiers"
    assert select(annual, date(2026, 12, 31), "none", "consummation_date", "object") is None
    amounts = select(annual, date(2027, 3, 3), "none", "consummation_date", "object")
    assert amounts.value == {
        "high": "143215",
        "middle": "85929",
        "five_percent": "28643",
        "low": "17902",
        "middle_fee": "4296",
        "low_fee": "1432",
    }
    selected = select(tiers, date(2027, 3, 3), "none", "consummation_date", "table")
    assert [(row["limit_kind"], row["limit"]) for row in selected.value] == [
        ("percent", "3"),
        ("USD", "middle_fee"),
        ("percent", "5"),
        ("USD", "low_fee"),
        ("percent", "8"),
    ]
    assert select(annual, date(2028, 1, 1), "none", "consummation_date", "object") is None
    assert select(tiers, date(2028, 1, 1), "none", "consummation_date", "table") is None


def test_marked_march_witness_and_local_schedule_remain_distinct(rt):
    from los.suite_data import read_los_setting

    day = date(2027, 3, 3)
    now = datetime(2027, 3, 3, 17, tzinfo=UTC)
    assert hpml._march_benchmark(rt.conn, "request-a", day, now) is None
    rt.conn.execute("INSERT INTO app_setting (key, value) VALUES (?, ?)", (hpml.MARCH_FIXTURE_REQUEST, "request-a"))
    legacy = hpml._march_benchmark(rt.conn, "request-a", day, now)
    assert legacy["apor"] == "7.280" and legacy["table_date"] == "2027-03-01"
    assert hpml._march_benchmark(rt.conn, "request-b", day, now) is None
    assert hpml._march_benchmark(rt.conn, "request-a", date(2027, 4, 1), now) is None
    local = read_los_setting(
        rt.conn,
        "hpml.apor.synthetic_schedule",
        day,
        unit="none",
        selector="rate_set_date",
        value_type="object",
    )
    assert local.value["synthetic_extrapolated"] is True
    assert local.value["rates"]["ref-apor-fixed-30-year"] == "7.30"
    assert Decimal(legacy["apor"]) != Decimal(local.value["rates"]["ref-apor-fixed-30-year"])


def test_trid_local_calendars_keep_observed_holiday_and_legal_day_distinct():
    from los.calendars import BD_G, BD_P, Calendars, add_days, is_business_day

    july_2, observed, legal = date(2026, 7, 2), date(2026, 7, 3), date(2026, 7, 4)
    calendars = Calendars(holidays={legal: observed}, office_closed=frozenset({july_2}))
    assert not is_business_day(july_2, BD_G, calendars)
    assert is_business_day(july_2, BD_P, calendars)
    assert not is_business_day(observed, BD_G, calendars)
    assert is_business_day(observed, BD_P, calendars)
    assert not is_business_day(legal, BD_P, calendars)
    assert add_days(date(2026, 7, 1), 1, BD_G, calendars) == date(2026, 7, 6)
    assert add_days(date(2026, 7, 1), 1, BD_P, calendars) == july_2


@pytest.mark.parametrize(
    ("days", "contract", "required"),
    [
        (90, "220000", False),
        (90, "220001", True),
        (91, "220001", False),
        (91, "240001", True),
        (180, "240000", False),
        (180, "240001", True),
        (181, "240001", False),
    ],
)
def test_local_hpml_resale_boundaries_use_dated_policy(rt, days, contract, required):
    from los.rules.base import evaluate
    from los.rules.sources import DatabaseSource
    from tests.rules import test_ar05

    ctx = test_ar05.documented_prior_sale(
        test_ar05.context(purposes=("purchase_dwelling",), collateral=test_ar05.seller_facts(days, "200000", contract))
    )
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx._source.binding_status = source.binding_status
    ctx._source.matched_release = source.matched_release
    ctx._source.setting = source.setting
    result = evaluate("AR-05", ctx, "CR1")
    assert result.outcome == "hpml" and result.details["second_appraisal_required"] is required
    assert any(row.key == "hpml.resale_appraisal_conditions" for row in ctx.setting_reads)
