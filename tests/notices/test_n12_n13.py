"""N-12 (risk-based pricing notice) and N-13 (credit score disclosure), 12 CFR 1022.73(a) and 1022.74(d)."""

import json
from datetime import date
from decimal import Decimal

import pytest

import los.deadlines.conditions  # noqa: F401  (registers the DL-30 event)
from los.deadlines.conditions import condition_state
from los.errors import ControlError, FactError
from los.notices import content
from los.notices.render import render
from los.notices.send import send_notice
from los.services import disclosures
from los.services.score_notice_basis import Basis, record_basis
from los.workflow.events import events_of, record_event

APP = "APP1"
CR = "CR1"
FACTORS = [
    "A recent late payment",
    "High use of revolving credit",
    "Many accounts with balances",
    "A short credit history",
    "Many recent inquiries",
    "A sixth factor",
]
BUILDERS = {"N-12": content.n12_data, "N-13": content.n13_data}
OUTCOMES = {"N-12": "notice_required", "N-13": "score_disclosure_exception"}


def put(rt, entity, entity_id, attribute, value, source="seed"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by="u1", change_reason="test change")


def key(rt, table, row_id, **columns):
    names = ", ".join(["id", *columns, "created_at", "created_by"])
    marks = ", ".join("?" * (len(columns) + 3))
    values = (row_id, *columns.values(), rt.clock.now().isoformat(), "u1")
    rt.conn.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", values)  # noqa: S608 - fixed test names


def determine(rt, outcome, report_ids=("RPT1",)):
    rt.conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-18'")
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-18', '2', 'credit_request', ?, ?, ?, ?)",
        (CR, outcome, json.dumps({"credit_report_ids": list(report_ids)}), rt.clock.now().isoformat()),
    )


@pytest.fixture
def app_rt(rt):
    key(rt, "application", APP)
    key(rt, "party", "P1")
    key(rt, "application_party", "AP1", application_id=APP, party_id="P1")
    put(rt, "application_party", "AP1", "role", "applicant")
    put(rt, "party", "P1", "legal_name", "Pat Sample")
    put(rt, "party", "P1", "party_kind", "individual")
    key(rt, "credit_request", CR, application_id=APP)
    key(rt, "pricing_terms", "PT1", credit_request_id=CR)
    put(rt, "pricing_terms", "PT1", "note_rate", Decimal("7.250"))
    key(rt, "credit_report", "RPT1", party_id="P1")
    put(rt, "credit_report", "RPT1", "cra_name", "Sample Credit Bureau")
    put(rt, "credit_report", "RPT1", "cra_address", "1 Example Way, Nowhere, IA 50000")
    put(rt, "credit_report", "RPT1", "cra_phone", "515-555-0100")
    key(rt, "credit_score", "SC1", credit_report_id="RPT1")
    for attribute, value in (
        ("score", 640),
        ("range_low", 300),
        ("range_high", 850),
        ("model_name", "Sample Score"),
        ("score_date", date(2027, 2, 15)),
        ("key_factors", FACTORS),
    ):
        put(rt, "credit_score", "SC1", attribute, value)
    return rt


def use_report(rt):
    put(rt, "pricing_terms", "PT1", "used_credit_report_id", "RPT1")
    put(rt, "pricing_terms", "PT1", "used_credit_score_id", "SC1")


def text_of(rt, notice_id):
    determine(rt, OUTCOMES[notice_id])
    return render(notice_id, BUILDERS[notice_id](rt, APP)).text


COMMON = (
    "Sample Credit Bureau (fictional)",
    "1 Example Way, Nowhere, IA 50000",
    "515-555-0100",
    "Pat Sample",
    "Credit score: 640",
    "300 to 850",
    "2027-02-15",
    "- A recent late payment",
    "- Many recent inquiries",
    "a number that takes into account information in a consumer report",
    "can change over time",
    "dispute",
    "www.consumerfinance.gov",
)


@pytest.mark.spec("DL-30")
def test_n12_has_each_item_of_1022_73_a(app_rt):
    use_report(app_rt)
    text = text_of(app_rt, "N-12")
    for part in (
        *COMMON,
        "includes information about your credit history",
        "set based on information from a consumer report",
        "may be less favorable than the terms offered to consumers with better credit histories",
        "verify the accuracy",
        "without charge",
        "within 60 days after you receive this notice",
        "To get your report",
        "was used to set the terms",
    ):
        assert part in text, part
    assert text.rstrip().endswith("This is not the model form of Appendix H.")


@pytest.mark.spec("DL-30")
def test_n13_has_each_item_of_1022_74_d(app_rt):
    use_report(app_rt)
    text = text_of(app_rt, "N-13")
    for part in (
        *COMMON,
        "record of your credit history",
        "pay your obligations on time",
        "how much you owe to creditors",
        "can affect whether you can obtain credit and what the cost of that credit will be",
        "NOTICE TO THE HOME LOAN APPLICANT",
        "HOW YOUR SCORE COMPARES",
        "your score is in this range",
        "verify the accuracy",
        "once during any 12-month period",
        "AnnualCreditReport.com",
        "1-877-322-8228",
    ):
        assert part in text, part
    assert text.count("% |") >= 6  # a bar graph with six bars or more
    assert text.rstrip().endswith("This is not the model form of Appendix H.")


@pytest.mark.spec("DL-30")
@pytest.mark.parametrize(
    ("factors", "printed"),
    [
        (FACTORS, FACTORS[:5]),  # one of the key factors is the number of inquiries: five
        (FACTORS[:4] + FACTORS[5:], FACTORS[:4]),  # no inquiry factor: four
        (FACTORS[:4] + FACTORS[5:] + FACTORS[4:5], FACTORS[:5]),  # the inquiry factor is the last one
    ],
)
def test_the_key_factors_have_the_limit_of_the_regulation(app_rt, factors, printed):
    use_report(app_rt)
    put(app_rt, "credit_score", "SC1", "key_factors", factors)
    determine(app_rt, "notice_required")
    (score,) = content.n12_data(app_rt, APP)["scores"]
    assert score["key_factors"] == printed


@pytest.mark.spec("DL-30")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_notice_needs_the_report_that_the_pricing_used(app_rt, notice_id):
    determine(app_rt, OUTCOMES[notice_id])
    with pytest.raises(FactError, match="used_credit_report_id"):
        BUILDERS[notice_id](app_rt, APP)


@pytest.mark.spec("DL-30")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_notice_needs_the_score_that_the_pricing_used(app_rt, notice_id):
    put(app_rt, "pricing_terms", "PT1", "used_credit_report_id", "RPT1")
    determine(app_rt, OUTCOMES[notice_id])
    with pytest.raises(FactError, match="used_credit_score_id"):
        BUILDERS[notice_id](app_rt, APP)


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.parametrize(
    ("notice_id", "outcome"),
    [
        ("N-12", "score_disclosure_exception"),
        ("N-13", "notice_required"),
        ("N-12", "not_applicable"),
        ("N-13", "indeterminate"),
        ("N-12", None),
    ],
)
def test_ar18_decides_which_notice_applies(app_rt, notice_id, outcome):
    use_report(app_rt)
    if outcome:
        determine(app_rt, outcome)
    with pytest.raises(ControlError, match="AR-18"):
        BUILDERS[notice_id](app_rt, APP)


@pytest.mark.spec("AR-18", "DL-30")
def test_a_report_that_ar18_does_not_read_is_refused(app_rt):
    use_report(app_rt)
    determine(app_rt, "notice_required", report_ids=("OTHER",))
    with pytest.raises(ControlError, match="AR-18"):
        content.n12_data(app_rt, APP)


@pytest.mark.spec("DL-30")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_send_records_the_event_of_dl30_after_the_approval(app_rt, notice_id):
    use_report(app_rt)
    determine(app_rt, OUTCOMES[notice_id])
    evidence = {
        "route": "n12" if notice_id == "N-12" else "d",
        "report_id": "RPT1",
        "score_id": "SC1",
        "provider": "Sample Credit Bureau",
    }
    if notice_id == "N-12":
        evidence["score_used"] = True
    record_basis(app_rt, APP, CR, "P1", evidence, by="u1")

    def send():
        sender = (
            disclosures.send_risk_based_pricing_notice
            if notice_id == "N-12"
            else disclosures.send_credit_score_disclosure
        )
        sender(app_rt, APP, method="us_mail", by="u1")

    if notice_id == "N-12":
        with pytest.raises(ControlError):
            send()
        assert not events_of(app_rt, APP, "risk_based_pricing_notice_sent")
        record_event(app_rt, APP, "EV-11", by="u1", payload={"decision": "approve"})
    send()
    (sent,) = events_of(app_rt, APP, "risk_based_pricing_notice_sent")
    assert sent.payload["credit_request_id"] == CR
    assert isinstance(sent.payload["score_duty_id"], int)
    assert sent.payload["notice_id"] == notice_id
    (communication_id,) = sent.payload["communication_ids"]
    recipient = app_rt.conn.execute(
        "SELECT recipient_party_id FROM communication WHERE communication_id = ?", (communication_id,)
    ).fetchone()
    assert recipient["recipient_party_id"] == "P1"
    assert condition_state(app_rt, APP, "DL-30") == "met"
    if notice_id == "N-13":
        record_event(app_rt, APP, "EV-11", by="u1", payload={"decision": "approve"})
        assert condition_state(app_rt, APP, "DL-30") == "met"
    send()
    assert condition_state(app_rt, APP, "DL-30") == "met"


@pytest.mark.spec("DL-30")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_legacy_single_consumer_send_without_provenance_does_not_satisfy_the_duty(app_rt, notice_id):
    use_report(app_rt)
    determine(app_rt, OUTCOMES[notice_id])
    record_event(app_rt, APP, "EV-11", by="u1", payload={"decision": "approve"})
    data = BUILDERS[notice_id](app_rt, APP)
    send_notice(app_rt, APP, notice_id, recipient_party_ids=["P1"], method="us_mail", by="u1", data=data)
    (sent,) = events_of(app_rt, APP, "risk_based_pricing_notice_sent")
    assert "score_duty_id" not in sent.payload
    assert condition_state(app_rt, APP, "DL-30") == "open"


def basis(monkeypatch, route, party="P1"):
    monkeypatch.setattr(
        "los.services.score_notice_basis.resolve",
        lambda rt, app, request, person: Basis(
            route,
            report_id="RPT1",
            score_id="SC1" if route in {"n12_score", "n13_d"} else None,
            provider="Actual Provider",
            evidence_event_id=42 if person == party else 43,
            evidence={"regular_agency": "Regular Agency"},
        ),
    )


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.parametrize(
    "route,notice", [("n12_score", "N-12"), ("n12_no_score", "N-12"), ("n13_d", "N-13"), ("n13_f", "N-13")]
)
def test_scoped_notice_routes(app_rt, monkeypatch, route, notice):
    basis(monkeypatch, route)
    data = content.score_notice_data(app_rt, APP, notice, CR, ["P1"])
    text = render(notice, data).text
    assert data["score_notice_route"] == route
    assert data["score_notice_basis_id"] == 42
    assert data["addressees"] == ["Pat Sample"]
    assert data["section_609g_combined"] == (route == "n13_d")
    if route in {"n12_score", "n13_d"}:
        assert "Credit score: 640" in text and "Actual Provider" in text
    else:
        assert data["scores"] == [] and "Credit score: 640" not in text
    if route == "n12_no_score":
        assert "was used to set the terms" not in text
    if route == "n13_f":
        assert "Regular Agency" in text and "generally unavailable" in text
        assert "AnnualCreditReport.com" in text and "dispute" in text
        assert "NOTICE TO THE HOME LOAN APPLICANT" not in text


@pytest.mark.spec("DL-30")
def test_joint_notice_requires_score_free_and_identical_complete_addresses(app_rt, monkeypatch):
    key(app_rt, "party", "P2")
    put(app_rt, "party", "P2", "legal_name", "Sam Sample")
    for party in ("P1", "P2"):
        address = f"A-{party}"
        key(app_rt, "address", address, party_id=party)
        for attribute, value in (
            ("address_type", "mailing"),
            ("line1", "1 Main St"),
            ("city", "Ames"),
            ("state", "IA"),
            ("postal_code", "50010"),
        ):
            put(app_rt, "address", address, attribute, value)
    basis(monkeypatch, "n12_no_score")
    data = content.score_notice_data(app_rt, APP, "N-12", CR, ["P1", "P2"])
    text = render("N-12", data).text
    assert "Pat Sample and Sam Sample" in text and "1 Main St" in text
    assert data["score_notice_basis_ids"] == {"P1": 42, "P2": 43}
    put(app_rt, "address", "A-P2", "postal_code", "50011")
    with pytest.raises(ControlError, match="same address"):
        content.score_notice_data(app_rt, APP, "N-12", CR, ["P1", "P2"])
    basis(monkeypatch, "n12_score")
    with pytest.raises(ControlError, match="score-free"):
        content.score_notice_data(app_rt, APP, "N-12", CR, ["P1", "P2"])


@pytest.mark.spec("AR-18", "DL-30")
def test_n12_names_decision_report_agencies_only_for_recipient(app_rt, monkeypatch):
    key(app_rt, "party", "P2")
    key(app_rt, "credit_decision", "D1", application_id=APP)
    for report, party, agency in (("RPT2", "P1", "Second Bureau"), ("RPT3", "P2", "Sibling Bureau")):
        key(app_rt, "credit_report", report, party_id=party)
        for field, value in (("cra_name", agency), ("cra_address", "2 Main St"), ("cra_phone", "555-0102")):
            put(app_rt, "credit_report", report, field, value)
    put(
        app_rt,
        "credit_decision",
        "D1",
        "credit_reports_used",
        [{"credit_report_id": "RPT1", "credit_score_ids": ["SC1"]}],
    )
    app_rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-17', '2', 'application', ?, 'content_required', ?, ?)",
        (
            APP,
            json.dumps({"decision_ids": ["D1"], "credit_report_ids": ["RPT1", "RPT2", "RPT3"]}),
            app_rt.clock.now().isoformat(),
        ),
    )
    basis(monkeypatch, "n12_score")
    data = content.score_notice_data(app_rt, APP, "N-12", CR, ["P1"])
    text = render("N-12", data).text
    assert "Sample Credit Bureau" in text and "Second Bureau" in text
    assert "Sibling Bureau" not in text and len(data["scores"]) == 1
