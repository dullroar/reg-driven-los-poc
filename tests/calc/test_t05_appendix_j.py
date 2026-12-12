"""Appendix J examples, checked before disclosure rounding."""

from decimal import ROUND_HALF_UP
from decimal import Decimal as D

import pytest

from los.calc.apr import appendix_j_rate


def flows(amount, count, t, fraction="0", first=None, last=None):
    return [
        (D(first if j == 0 and first else last if j == count - 1 and last else amount), t + j, D(fraction))
        for j in range(count)
    ]


def F(a, b):
    return D(a) / D(b)


@pytest.mark.spec("050")
@pytest.mark.parametrize(
    "advance,payments,w,expected",
    [
        ("1000", flows("33.61", 36, 1), D(12), "12.83"),
        ("5000", flows("230", 24, 1), D(12), "9.69"),
        ("6000", flows("200", 36, 1, F(19, 30)), D(12), "11.82"),
        ("5000", flows("219.17", 24, 0, F(6, 15)), D(24), "10.34"),
        ("10000", flows("385", 40, 1, F(39, 90)), D(4), "8.97"),
        ("500", flows("17.60", 30, 4, F(4, 7)), D(52), "14.96"),
        ("5000", flows("230", 24, 1, first="250"), D(12), "10.08"),
        ("400", flows("38.31", 12, 1, F(5, 28), first="39.50"), D(13), "28.50"),
        ("5000", flows("230", 24, 1, last="280"), D(12), "10.50"),
        ("200", flows("9.50", 20, 0, F(8, 14), last="30"), D(26), "12.22"),
        ("5000", flows("230", 24, 1, first="250", last="280"), D(12), "10.90"),
        ("8000", flows("465", 20, 0, F(52, 60), first="449.36", last="200"), D(6), "7.30"),
        ("1000", flows("1080", 1, 1), D(365) / 255, "11.45"),
        ("1000", flows("1044", 1, 1), D(2), "8.80"),
        ("1000", flows("1135.19", 1, 1, F(6, 12)), D(1), "8.76"),
        ("1000", flows("1240", 1, 2), D(1), "11.36"),
        (
            "2135",
            flows("100", 9, 0, F(26, 28))
            + flows("100", 6, 10, F(12, 28))
            + flows("100", 6, 16, F(26, 28))
            + flows("100", 3, 23, F(12, 28)),
            D(13),
            "12.00",
        ),
        (
            "7350",
            flows("1000", 3, 6, F(12, 30))
            + flows("2000", 1, 12, F(12, 30))
            + flows("750", 3, 18, F(12, 30))
            + flows("1000", 1, 22, F(29, 30)),
            D(12),
            "10.22",
        ),
        (
            "39688.56",
            sum(
                (
                    flows(x, 12, 1 + 12 * j, F(21, 30))
                    for j, x in enumerate(
                        (
                            "291.81 300.18 308.78 317.61 326.65 335.92 345.42 355.15 365.12 375.33 "
                            "385.76 385.42 385.03 384.62 384.17 383.67 383.13 382.54 381.90 381.20 "
                            "380.43 379.60 378.68 377.69 376.60 375.42 374.13 372.72 371.18 369.50"
                        ).split()
                    )
                ),
                [],
            ),
            D(12),
            "9.80",
        ),
    ],
)
def test_official_single_advance(advance, payments, w, expected):
    result = appendix_j_rate([(D(advance), 0, D(0))], payments, w, (D("0"), D("1")))
    assert result.quantize(D(".01"), ROUND_HALF_UP) == D(expected)


@pytest.mark.spec("050", "AT-67")
def test_official_construction():
    advances = [(D("20000"), 0, D(0)), (D("20000"), 2, F(2, 30)), (D("20000"), 5, F(8, 30))]
    assert appendix_j_rate(advances, flows("612.36", 240, 8), D(12), (D(0), D(1))).quantize(
        D(".01"), ROUND_HALF_UP
    ) == D("10.25")


@pytest.mark.spec("050")
def test_official_student_loan_has_two_positive_roots():
    advances = [
        (D(amount), t, F(4, 30))
        for amount, offsets in [("1800", (2, 14, 26, 38)), ("1000", (6, 18, 30, 42))]
        for t in offsets
    ]
    payments = flows("240", 50, 0)
    first = appendix_j_rate(advances, payments, D(12), (D(".02"), D(".03")))
    second = appendix_j_rate(advances, payments, D(12), (D(".7"), D(".8")))
    assert first.quantize(D(".01"), ROUND_HALF_UP) == D("32.04")
    assert second.quantize(D(".01"), ROUND_HALF_UP) == D("922.11")


def test_general_accuracy_limits_require_classification():
    from los.calc.apr import apr_within_general_tolerance

    assert apr_within_general_tolerance(D("7"), D("7.125"), irregular=False)
    assert not apr_within_general_tolerance(D("7"), D("7.126"), irregular=False)
    assert apr_within_general_tolerance(D("7"), D("7.25"), irregular=True)
    assert not apr_within_general_tolerance(D("7"), D("7.251"), irregular=True)


@pytest.mark.spec("050", "AT-67")
@pytest.mark.parametrize(
    "start,end,kind,size,whole,fraction",
    [
        ("1978-02-10", "1978-04-01", "month", 1, 1, F(19, 30)),
        ("1978-02-23", "1978-03-01", "semimonth", 1, 0, F(6, 15)),
        ("1978-05-23", "1978-10-01", "month", 3, 1, F(39, 90)),
        ("1978-03-20", "1978-04-21", "week", 1, 4, F(4, 7)),
        ("1979-04-10", "1979-06-12", "month", 1, 2, F(2, 30)),
        ("1979-04-10", "1979-09-18", "month", 1, 5, F(8, 30)),
    ],
)
def test_official_date_coordinates(start, end, kind, size, whole, fraction):
    from datetime import date

    from los.calc.apr import appendix_j_interval

    assert appendix_j_interval(date.fromisoformat(start), date.fromisoformat(end), kind, size) == (whole, fraction)


@pytest.mark.spec("050")
def test_comment_step_rate():
    payments = flows("210.71", 24, 1) + flows("220.25", 24, 25) + flows("222.59", 12, 49)
    rate = appendix_j_rate([(D("10000"), 0, D(0))], payments, D(12), (D(0), D(1)))
    assert rate.quantize(D(".01"), ROUND_HALF_UP) == D("10.75")


@pytest.mark.spec("050")
@pytest.mark.parametrize("advance,payment,expected", [("47906.25", "457.37", "10.75"), ("46812.50", "457.37", "11.03")])
def test_appendix_d_part_two_actuarial_computation(advance, payment, expected):
    rate = appendix_j_rate([(D(advance), 0, D(0))], flows(payment, 360, 3, D(".5")), D(12), (D(0), D(1)))
    assert rate.quantize(D(".01"), ROUND_HALF_UP) == D(expected)


@pytest.mark.spec("050")
@pytest.mark.parametrize("payment,expected", [("26093.75", "20.94"), ("27187.50", "31.88")])
def test_appendix_d_part_one_estimate_equation(payment, expected):
    rate = appendix_j_rate([(D("24000"), 0, D(0))], flows(payment, 1, 1), D(12) / 5, (D(0), D(1)))
    assert rate.quantize(D(".01"), ROUND_HALF_UP) == D(expected)


@pytest.mark.spec("050")
def test_dated_construction_schedule():
    from datetime import date

    from los.calc.apr import dated_monthly_apr

    advances = [(date(1979, 4, 10), D("20000")), (date(1979, 6, 12), D("20000")), (date(1979, 9, 18), D("20000"))]
    payments = [(date(1979 + (11 + n) // 12, (11 + n) % 12 + 1, 10), D("612.36")) for n in range(240)]
    assert dated_monthly_apr(date(1979, 4, 10), advances, payments).quantize(D(".01"), ROUND_HALF_UP) == D("10.25")


@pytest.mark.spec("050")
def test_dated_schedule_rejects_interleaved_advances():
    from datetime import date

    from los.calc.apr import dated_monthly_apr

    with pytest.raises(ValueError, match="chronology"):
        dated_monthly_apr(date(1978, 7, 1), [(date(1978, 9, 5), D("1800"))], [(date(1978, 7, 1), D("240"))])


@pytest.mark.spec("050")
def test_supported_unit_selection_skips_and_ties():
    from datetime import date, timedelta

    from los.calc.apr import select_appendix_j_unit

    start = date(1978, 1, 25)
    offsets = [26 + 28 * n for n in range(9)] + [292 + 28 * n for n in range(6)]
    offsets += [474 + 28 * n for n in range(6)] + [656 + 28 * n for n in range(3)]
    dates = [start + timedelta(days=n) for n in offsets]
    assert select_appendix_j_unit(start, [start], dates) == ("week", 4)
    weekly = [start + timedelta(days=n) for n in (7, 14, 28, 42)]
    assert select_appendix_j_unit(start, [start], weekly) == ("week", 1)
    with pytest.raises(ValueError, match="unit"):
        select_appendix_j_unit(start, [start], [start + timedelta(days=8)])


@pytest.mark.spec("050")
def test_official_skipped_four_week_dated_schedule():
    from datetime import date, timedelta

    from los.calc.apr import dated_apr

    start = date(1978, 1, 25)
    offsets = [26 + 28 * n for n in range(9)] + [292 + 28 * n for n in range(6)]
    offsets += [474 + 28 * n for n in range(6)] + [656 + 28 * n for n in range(3)]
    rate = dated_apr(start, [(start, D("2135"))], [(start + timedelta(days=n), D("100")) for n in offsets])
    assert rate.quantize(D(".01"), ROUND_HALF_UP) == D("12.00")


@pytest.mark.spec("050")
def test_end_of_month_payment_calendar_counts_full_months():
    from datetime import date

    from los.calc.apr import select_appendix_j_unit

    start = date(2024, 1, 31)
    payments = [date(2024, 2, 29), date(2024, 3, 31), date(2024, 4, 30)]
    assert select_appendix_j_unit(start, [start], payments) == ("month", 1)


@pytest.mark.spec("050", "AT-66")
def test_odd_final_payment_alone_uses_regular_accuracy_limit():
    from los.calc.apr import apr_within_general_tolerance

    actual = appendix_j_rate([(D("5000"), 0, D(0))], flows("230", 24, 1, last="280"), D(12), (D(0), D(1)))
    assert actual.quantize(D(".01"), ROUND_HALF_UP) == D("10.50")
    from decimal import localcontext

    with localcontext() as ctx:
        ctx.prec = 80
        assert apr_within_general_tolerance(actual + D(".125"), actual, irregular=False)
        assert not apr_within_general_tolerance(actual + D(".126"), actual, irregular=False)
