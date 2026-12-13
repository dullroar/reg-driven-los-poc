"""Tolerance calculations keep charge increases and group totals separate."""

from decimal import Decimal as D

import pytest

from los.calc.tolerance import Charge, calculate_tolerance


@pytest.mark.spec("077", "078", "AT-61")
def test_tolerance_official_refund_components():
    charges = [Charge(str(i), "zero", D("100"), D(str(100 + excess))) for i, excess in enumerate((30, 25, 25, 15))]
    charges.append(Charge("group", "ten_percent_aggregate", D("1000"), D("1190"), obtained=True))
    result = calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0"))
    assert result.zero_excess == D("95")
    assert result.group_excess == D("90")
    assert result.refund == D("185")


@pytest.mark.spec("AT-62")
def test_tolerance_unobtained_and_unknown_service():
    charges = [
        Charge("pest", "ten_percent_aggregate", D("100"), D("0"), obtained=False),
        Charge("other", "ten_percent_aggregate", D("900"), D("1000"), obtained=True),
    ]
    assert calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0")).refund == D("10")
    for final, excess in (("1100", "0"), ("1100.01", "0.01")):
        group = Charge("group", "ten_percent_aggregate", D("1000"), D(final), obtained=True)
        assert calculate_tolerance([group], estimated_credits=D("0"), actual_credits=D("0")).refund == D(excess)
    charges[0] = Charge("pest", "ten_percent_aggregate", D("100"), D("0"))
    assert calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0")) is None


@pytest.mark.spec("AT-76")
def test_tolerance_credits_and_prior_refund():
    result = calculate_tolerance([], estimated_credits=D("750"), actual_credits=D("500"), prior_refund=D("50"))
    assert result.credit_excess == D("250")
    assert result.refund == D("200")
    reduced_fee = [Charge("appraisal", "zero", D("750"), D("700"))]
    reduced_credit = calculate_tolerance(reduced_fee, estimated_credits=D("750"), actual_credits=D("700"))
    assert reduced_credit.zero_excess == D("0")
    assert reduced_credit.credit_excess == reduced_credit.refund == D("50")


@pytest.mark.parametrize(
    ("baseline", "final", "expected"),
    [
        ("1000", "1080", "0"),
        ("1000", "1010", "0"),
        ("1000", "1100", "0"),
        ("1000", "1100.01", "0.01"),
    ],
)
def test_tolerance_group_threshold(baseline, final, expected):
    result = calculate_tolerance(
        [Charge("group", "ten_percent_aggregate", D(baseline), D(final), obtained=True)],
        estimated_credits=D("0"),
        actual_credits=D("0"),
    )
    assert result.refund == D(expected)


def test_tolerance_zero_class_decreases_do_not_offset_increases():
    result = calculate_tolerance(
        [Charge("a", "zero", D("100"), D("250")), Charge("b", "zero", D("100"), D("0"))],
        estimated_credits=D("0"),
        actual_credits=D("0"),
    )
    assert result.refund == D("150")


def test_tolerance_rejects_duplicate_charge_identifiers():
    charge = Charge("a", "zero", D("1"), D("2"))
    with pytest.raises(ValueError):
        calculate_tolerance([charge, charge], estimated_credits=D("0"), actual_credits=D("0"))


@pytest.mark.spec("AT-63")
def test_tolerance_revision_group_five_plus_six_timing():
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    base = {"title": ("ten_percent_aggregate", D("1000")), "unrelated": ("zero", D("100"))}
    revisions = [
        Revision(
            "changed_settlement",
            date(2027, 3, 1),
            date(2027, 3, 11),
            date(2027, 3, 11),
            "LE",
            {"title": D("50")},
            {"title": D("1110")},
            "evidence-a",
        ),
        Revision(
            "changed_settlement",
            date(2027, 3, 8),
            date(2027, 3, 11),
            date(2027, 3, 11),
            "LE",
            {"title": D("60")},
            {"title": D("1110")},
            "evidence-b",
        ),
    ]
    result = revised_baseline(base, revisions, consummation=date(2027, 3, 19), first_cd=None, calendars=Calendars())
    assert result["title"] == D("1110")
    assert result["unrelated"] == D("100")
    late = [
        revisions[0],
        Revision(
            "changed_settlement",
            date(2027, 3, 8),
            date(2027, 3, 12),
            date(2027, 3, 12),
            "LE",
            {"title": D("60")},
            {"title": D("1110")},
            "evidence-b",
        ),
    ]
    assert revised_baseline(base, late, consummation=date(2027, 3, 19), first_cd=None, calendars=Calendars())[
        "title"
    ] == D("1000")


def test_tolerance_revision_le_cutoffs_and_cd_baseline():
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    original = {"appraisal": ("zero", D("200"))}
    args = {"consummation": date(2027, 3, 19), "first_cd": date(2027, 3, 12), "calendars": Calendars()}
    on_cd = Revision(
        "changed_settlement",
        date(2027, 3, 11),
        date(2027, 3, 12),
        date(2027, 3, 12),
        "LE",
        {"appraisal": D("200")},
        {"appraisal": D("400")},
        "doc",
    )
    assert revised_baseline(original, [on_cd], **args)["appraisal"] == D("200")
    corrected_cd = Revision(
        "changed_settlement",
        date(2027, 3, 11),
        date(2027, 3, 12),
        date(2027, 3, 12),
        "CD",
        {"appraisal": D("200")},
        {"appraisal": D("400")},
        "doc",
    )
    assert revised_baseline(original, [corrected_cd], **args)["appraisal"] == D("400")
    late_receipt = Revision(
        "changed_settlement",
        date(2027, 3, 14),
        date(2027, 3, 15),
        date(2027, 3, 17),
        "LE",
        {"appraisal": D("200")},
        {"appraisal": D("400")},
        "doc",
    )
    assert revised_baseline(
        original, [late_receipt], consummation=date(2027, 3, 19), first_cd=None, calendars=Calendars()
    )["appraisal"] == D("200")


def test_tolerance_consumer_requested_group_revision_does_not_need_threshold():
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    base = {"title": ("ten_percent_aggregate", D("1000")), "unrelated": ("zero", D("100"))}
    revision = Revision(
        "consumer_requested",
        date(2027, 3, 8),
        date(2027, 3, 11),
        date(2027, 3, 11),
        "CD",
        {"title": D("50")},
        {"title": D("1050")},
        "doc",
    )
    assert revised_baseline(
        base, [revision], consummation=date(2027, 3, 19), first_cd=date(2027, 3, 11), calendars=Calendars()
    )["title"] == D("1050")


def test_tolerance_construction_does_not_reset_without_original_reservation():
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    revision = Revision(
        "construction_delay",
        date(2027, 1, 4),
        date(2027, 1, 5),
        date(2027, 1, 5),
        "CD",
        {"fee": D("100")},
        {"fee": D("200")},
        "doc",
    )
    assert revised_baseline(
        {"fee": ("zero", D("100"))},
        [revision],
        consummation=date(2027, 5, 1),
        first_cd=date(2027, 1, 5),
        calendars=Calendars(),
    )["fee"] == D("100")


def test_tolerance_construction_revision_requires_original_notice_and_timing():
    from datetime import date

    from los.calc.tolerance_revision import ConstructionEvidence, Revision, revised_baseline
    from los.calendars import Calendars

    facts = ConstructionEvidence(
        original_on=date(2027, 1, 1),
        expected_settlement_on=date(2027, 5, 1),
        initial_construction=True,
        original_reservation=True,
        permit_issued_on=None,
    )
    revision = Revision(
        "construction_delay",
        date(2027, 1, 4),
        date(2027, 1, 5),
        date(2027, 1, 5),
        "CD",
        {"fee": D("100")},
        {"fee": D("200")},
        "doc",
        construction=facts,
    )
    base = {"fee": ("zero", D("100"))}
    assert revised_baseline(
        base, [revision], consummation=date(2027, 5, 1), first_cd=date(2027, 1, 5), calendars=Calendars()
    )["fee"] == D("200")
    missing = ConstructionEvidence(date(2027, 1, 1), date(2027, 5, 1), True, False, None)
    from dataclasses import replace

    assert revised_baseline(
        base,
        [replace(revision, construction=missing)],
        consummation=date(2027, 5, 1),
        first_cd=date(2027, 1, 5),
        calendars=Calendars(),
    )["fee"] == D("100")


def test_tolerance_credit_revision_requires_both_disclosed_credit_snapshots():
    from datetime import date

    from los.calc.tolerance_revision import CreditDisclosure, credit_revision_baseline
    from los.calendars import Calendars

    original = CreditDisclosure("initial-le", D("500"), D("250"))
    revised = CreditDisclosure("revised-cd", D("400"), D("100"))
    assert credit_revision_baseline(
        original,
        revised,
        cause_document="lock-doc",
        reason="rate_lock",
        information_on=date(2027, 3, 8),
        provided_on=date(2027, 3, 11),
        received_on=date(2027, 3, 11),
        disclosure_kind="CD",
        consummation=date(2027, 3, 19),
        first_cd=date(2027, 3, 11),
        calendars=Calendars(),
    ) == D("500")
    assert (
        credit_revision_baseline(
            original,
            None,
            cause_document="lock-doc",
            reason="rate_lock",
            information_on=date(2027, 3, 8),
            provided_on=date(2027, 3, 11),
            received_on=date(2027, 3, 11),
            disclosure_kind="CD",
            consummation=date(2027, 3, 19),
            first_cd=date(2027, 3, 11),
            calendars=Calendars(),
        )
        is None
    )


def test_tolerance_unrounded_excess_is_distinct_from_remaining_refund():
    result = calculate_tolerance(
        [Charge("fee", "ten_percent_aggregate", D("0.05"), D("1.00"), obtained=True)],
        estimated_credits=D("0"),
        actual_credits=D("0"),
        prior_refund=D("0.20"),
    )
    assert result.total_excess == D("0.945")
    assert result.refund == D("0.745")


def test_tolerance_reports_each_zero_charge_excess():
    result = calculate_tolerance(
        [
            Charge("one", "zero", D("100"), D("130")),
            Charge("two", "zero", D("100"), D("75")),
            Charge("three", "zero", D("100"), D("125")),
        ],
        estimated_credits=D("0"),
        actual_credits=D("0"),
    )
    assert result.zero_charge_excesses == {"one": D("30"), "two": D("0"), "three": D("25")}
    assert result.zero_excess == D("55")


@pytest.mark.spec("AT-78")
def test_tolerance_net_recording_fee_after_refund():
    result = calculate_tolerance(
        [Charge("recording", "ten_percent_aggregate", D("100"), D("100") - D("30"), obtained=True)],
        estimated_credits=D("0"),
        actual_credits=D("0"),
    )
    assert result.refund == D("0")
    group = [
        Charge("settlement agent", "ten_percent_aggregate", D("300"), D("380"), obtained=True),
        Charge("other", "ten_percent_aggregate", D("700"), D("700"), obtained=True),
    ]
    result = calculate_tolerance(group, estimated_credits=D("0"), actual_credits=D("0"))
    assert result.group_excess == result.refund == D("0")


def test_tolerance_affiliate_appraisal_200_to_400_timely_and_late():
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    original = {"affiliate-appraisal": ("zero", D("200"))}
    timely = Revision(
        "changed_settlement",
        date(2027, 3, 8),
        date(2027, 3, 11),
        date(2027, 3, 11),
        "CD",
        {"affiliate-appraisal": D("200")},
        {"affiliate-appraisal": D("400")},
        "evidence",
    )
    from dataclasses import replace

    late = replace(timely, provided_on=date(2027, 3, 12), received_on=date(2027, 3, 12))
    args = {"consummation": date(2027, 3, 19), "first_cd": date(2027, 3, 11), "calendars": Calendars()}
    for revision, excess in ((timely, D("0")), (late, D("200"))):
        base = revised_baseline(original, [revision], **args)
        result = calculate_tolerance(
            [Charge("affiliate-appraisal", "zero", base["affiliate-appraisal"], D("400"))],
            estimated_credits=D("0"),
            actual_credits=D("0"),
        )
        assert result.refund == excess


@pytest.mark.spec("AT-79", "AT-80")
def test_tolerance_revised_estimate_resets_only_timely_authorized_charges():
    from dataclasses import replace
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    initial = {
        "appraisal": ("zero", D("200")),
        "title": ("ten_percent_aggregate", D("400")),
        "other": ("ten_percent_aggregate", D("1600")),
    }
    revision = Revision(
        "changed_settlement",
        date(2027, 3, 8),
        date(2027, 3, 11),
        date(2027, 3, 11),
        "LE",
        {"appraisal": D("200"), "title": D("100")},
        {"appraisal": D("400"), "title": D("500")},
        "Fictional settlement evidence",
    )
    for current, close, first_cd, baseline in (
        (revision, date(2027, 3, 19), date(2027, 3, 15), D("400")),
        (
            replace(revision, provided_on=date(2027, 3, 12), received_on=date(2027, 3, 12)),
            date(2027, 3, 19),
            date(2027, 3, 15),
            D("200"),
        ),
        (revision, date(2027, 3, 15), date(2027, 3, 12), D("200")),
        (revision, date(2027, 3, 19), date(2027, 3, 11), D("200")),
    ):
        result = revised_baseline(initial, [current], consummation=close, first_cd=first_cd, calendars=Calendars())
        assert result == {"appraisal": baseline, "title": D("400"), "other": D("1600")}
        charges = [
            Charge("appraisal", "zero", result["appraisal"], D("400")),
            Charge("title", "ten_percent_aggregate", result["title"], D("500"), obtained=True),
            Charge("other", "ten_percent_aggregate", result["other"], D("1600"), obtained=True),
        ]
        excess = calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0"))
        assert excess.zero_excess == D("400") - baseline
        assert excess.group_excess == D("0")


def test_rate_lock_points_decrease_requires_matching_timely_revision():
    from dataclasses import replace
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    initial = {"points": ("zero", D("200"))}
    change = Revision(
        "rate_lock",
        date(2027, 3, 8),
        date(2027, 3, 11),
        date(2027, 3, 11),
        "LE",
        {"points": D("-100")},
        {"points": D("100")},
        "lock evidence",
    )
    args = {"consummation": date(2027, 3, 19), "first_cd": None, "calendars": Calendars()}
    assert revised_baseline(initial, [change], **args)["points"] == D("100")
    for bad in (
        replace(change, reason="consumer_requested"),
        replace(change, disclosed={"points": D("120")}),
        replace(change, provided_on=date(2027, 3, 12), received_on=date(2027, 3, 12)),
        replace(change, increases={"points": D("-300")}, disclosed={"points": D("-100")}),
    ):
        assert revised_baseline(initial, [bad], **args)["points"] == D("200")


def test_tolerance_rate_lock_increased_credits_require_a_timely_revision():
    from datetime import date

    from los.calc.tolerance_revision import CreditDisclosure, credit_revision_baseline
    from los.calendars import Calendars

    original = CreditDisclosure("initial", D("500"), D("250"))
    revised = CreditDisclosure("revised", D("600"), D("300"))
    args = {
        "cause_document": "lock-proof",
        "reason": "rate_lock",
        "information_on": date(2027, 3, 8),
        "received_on": date(2027, 3, 11),
        "disclosure_kind": "CD",
        "consummation": date(2027, 3, 19),
        "first_cd": date(2027, 3, 11),
        "calendars": Calendars(),
    }
    assert credit_revision_baseline(original, revised, provided_on=date(2027, 3, 11), **args) == D("900")
    args["received_on"] = date(2027, 3, 12)
    assert credit_revision_baseline(original, revised, provided_on=date(2027, 3, 12), **args) == D("750")
