"""Tolerance calculations keep charge increases and group totals separate."""

from decimal import Decimal as D

import pytest

from los.calc.tolerance import Charge, calculate_tolerance


@pytest.mark.spec("077", "078")
def test_tolerance_official_refund_components():
    charges = [Charge(str(i), "zero", D("100"), D(str(100 + excess))) for i, excess in enumerate((30, 25, 25, 15))]
    charges.append(Charge("group", "ten_percent_aggregate", D("1000"), D("1190"), obtained=True))
    result = calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0"))
    assert result.zero_excess == D("95")
    assert result.group_excess == D("90")
    assert result.refund == D("185")


def test_tolerance_unobtained_and_unknown_service():
    charges = [
        Charge("pest", "ten_percent_aggregate", D("100"), D("0"), obtained=False),
        Charge("other", "ten_percent_aggregate", D("900"), D("1000"), obtained=True),
    ]
    assert calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0")).refund == D("10")
    charges[0] = Charge("pest", "ten_percent_aggregate", D("100"), D("0"))
    assert calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0")) is None


def test_tolerance_credits_and_prior_refund():
    result = calculate_tolerance([], estimated_credits=D("750"), actual_credits=D("500"), prior_refund=D("50"))
    assert result.credit_excess == D("250")
    assert result.refund == D("200")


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


def test_tolerance_revision_group_five_plus_six_timing():
    from datetime import date

    from los.calc.tolerance_revision import Revision, revised_baseline
    from los.calendars import Calendars

    base = {"title": ("ten_percent_aggregate", D("1000"))}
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

    base = {"title": ("ten_percent_aggregate", D("1000"))}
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
