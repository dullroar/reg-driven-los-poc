"""Scratch tests of scoped Regulation X disclosure decisions."""

from datetime import date, datetime

from los.deadlines.respa_x_timing import Act, Duty, assess

D = date.fromisoformat
T = datetime.fromisoformat


def act(kind, when, **changes):
    fields = dict(
        kind=kind,
        application_id="A",
        request_id="R",
        trigger_id=1,
        event_id=2,
        occurred_at=T(when),
        recipient_id="P",
        authoritative=True,
    )
    fields.update(changes)
    return Act(**fields)


def case(rule="DL-36", **changes):
    fields = dict(
        rule=rule,
        application_id="A",
        request_id="R",
        trigger_id=1,
        trigger_at=T("2027-03-05T10:00:00"),
        recipients=frozenset({"P"}),
        coverage="covered",
        route="other",
        office_open_days=frozenset({D("2027-03-06"), D("2027-03-08"), D("2027-03-09")}),
        purchase=True,
        written_application=True,
        heloc=False,
        booklet_excluded=False,
        settlement_at=None,
        all_settlement_parties_attend=None,
        hud_no_seller_refinance=True,
        hud_lender_is_agent=True,
        hud_meeting_held=True,
        hud_waiver=False,
        deadline_end=T("2027-03-09T17:00:00"),
    )
    fields.update(changes)
    return Duty(**fields)


def test_respa_x_partial_exemptions_and_unknown_route():
    for rule in ("DL-36", "DL-37", "DL-38"):
        for route in ("partial_trid", "partial_3h"):
            assert assess(case(rule, route=route), (), T("2027-03-15T12:00:00")).status == "not_applicable"
        assert assess(case(rule, route="unknown"), (), T("2027-03-15T12:00:00")).status == "review"


def test_respa_x_booklet_and_gfe_independent_application_triggers():
    now = T("2027-03-08T12:00:00")
    assert assess(case(written_application=False), (), now).status == "not_applicable"
    assert assess(case("DL-37", written_application=False), (), now).status == "open"
    assert assess(case(written_application=None), (), now).status == "review"


def test_respa_x_early_denial_and_withdrawal_are_rule_specific():
    now = T("2027-03-15T12:00:00")
    denial = act("denial", "2027-03-08T10:00:00")
    withdrawal = act("withdrawal", "2027-03-08T10:00:00")
    assert assess(case(), (denial,), now).status == "not_applicable"
    assert assess(case(), (withdrawal,), now).status == "missed"
    assert assess(case("DL-37"), (withdrawal,), now).status == "not_applicable"
    assert assess(case("DL-37"), (act("denial", "2027-03-10T10:00:00"),), now).status == "missed"


def test_respa_x_evidence_is_scoped_real_and_retain_late_proof():
    now = T("2027-03-15T12:00:00")
    for updates in ({"request_id": "wrong"}, {"trigger_id": 4}, {"recipient_id": "other"}, {"authoritative": False}):
        assert assess(case(), (act("delivery", "2027-03-08T10:00:00", **updates),), now).status == "missed"
    assert assess(case(), (act("simulation", "2027-03-08T10:00:00"),), now).status == "missed"
    assert assess(case(), (act("delivery", "2027-03-09T10:00:00"),), now).status == "met"
    result = assess(case(), (act("delivery", "2027-03-10T10:00:00"),), now)
    assert (result.status, result.evidence_id) == ("missed", 2)


def test_respa_x_heloc_alternatives_and_hud_special_path():
    now = T("2027-03-15T12:00:00")
    for rule, kind in (("DL-36", "heloc_brochure"), ("DL-37", "heloc_z_disclosures")):
        assert assess(case(rule, heloc=True), (), now).status == "review"
        assert (
            assess(case(rule, heloc=True), (act(kind, "2027-03-05T10:01:00", alternative_complies=True),), now).status
            == "met"
        )
    assert assess(case("DL-38", heloc=True), (), now).status == "not_applicable"


def test_respa_x_hud_actual_settlement_and_absent_party_review():
    settlement = T("2027-03-12T10:00:00")
    now = T("2027-03-15T12:00:00")
    duty = case("DL-38", settlement_at=settlement, all_settlement_parties_attend=True)
    assert assess(duty, (act("delivery", "2027-03-12T09:00:00"),), now).status == "met"
    assert assess(duty, (act("delivery", "2027-03-12T11:00:00"),), now).status == "missed"
    assert assess(case("DL-38", settlement_at=settlement), (), now).status == "review"


def test_respa_x_booklet_exceptions_and_hud_parties_are_conservative():
    now = T("2027-03-15T12:00:00")
    assert assess(case(booklet_excluded=True), (), now).status == "not_applicable"
    assert assess(case(booklet_excluded=None), (), now).status == "review"
    settlement = T("2027-03-12T10:00:00")
    multiple = case(
        "DL-38", settlement_at=settlement, all_settlement_parties_attend=True, recipients=frozenset({"P", "SELLER"})
    )
    assert assess(multiple, (act("delivery", "2027-03-12T09:00:00"),), now).status == "review"
    assert (
        assess(case("DL-37", heloc=True), (act("heloc_z_disclosures", "2027-03-05T10:01:00"),), now).status == "review"
    )


def test_respa_x_same_day_deadline_needs_proven_clock_boundary():
    now = T("2027-03-15T12:00:00")
    assert assess(case(deadline_end=None), (act("delivery", "2027-03-09T16:00:00"),), now).status == "review"
    assert assess(case(), (act("denial", "2027-03-09T16:00:00"),), now).status == "not_applicable"
    assert assess(case(), (act("delivery", "2027-03-09T18:00:00"),), now).status == "missed"


def test_respa_x_hud_borrower_only_does_not_satisfy_purchase_or_unknown_parties():
    now = T("2027-03-15T12:00:00")
    settle = T("2027-03-12T10:00:00")
    proof = (act("delivery", "2027-03-12T09:00:00"),)
    for overrides in (
        {"hud_no_seller_refinance": False},
        {"hud_lender_is_agent": None},
        {"hud_meeting_held": False},
        {"hud_waiver": True},
    ):
        duty = case("DL-38", settlement_at=settle, all_settlement_parties_attend=True, **overrides)
        assert assess(duty, proof, now).status == "review"


def test_respa_x_business_days_use_institution_date_not_source_offset():
    duty = case(trigger_at=T("2027-03-06T00:30:00+00:00"), deadline_end=None)
    result = assess(duty, (), T("2027-03-10T12:00:00+00:00"))
    assert (result.due, result.status) == (D("2027-03-09"), "missed")
