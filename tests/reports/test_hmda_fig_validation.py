from pathlib import Path

import pytest

from los.reports.hmda_fig_layout import load_guide
from los.reports.hmda_fig_validation import validate_fig

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"


def fixture(year=2027):
    ts = [""] * 15
    for pos, value in {
        1: "1",
        2: "Example Bank",
        3: str(year),
        4: "4",
        5: "Contact",
        6: "555-555-1234",
        7: "person@example.org",
        8: "1 Main",
        9: "Ames",
        10: "IA",
        11: "50010",
        12: "1",
        13: "1",
        14: "12-3456789",
        15: "10BX939C5543TQA1144M",
    }.items():
        ts[pos - 1] = value
    lar = [""] * 110
    for pos, value in {
        1: "2",
        2: ts[14],
        3: "10BX939C5543TQA1144M999143X38",
        4: f"{year}0101",
        11: "3",
        12: f"{year}0201",
        57: "NA",
        62: "8888",
        63: "9999",
        64: "9",
        66: "10",
        68: "9",
        72: "Reason",
        73: "NA",
        74: "NA",
        75: "NA",
        76: "NA",
        77: "NA",
        78: "NA",
        79: "NA",
        80: "NA",
        95: "NA",
    }.items():
        lar[pos - 1] = value
    return ts, lar


def validate(ts, lar, year=2027, **kwargs):
    text = "|".join(ts) + "\n" + "|".join(lar) + "\n"
    return validate_fig(text, load_guide(REFERENCE, year), reference_dir=REFERENCE, **kwargs)


def test_edition_scope_and_registered_institution():
    ts, lar = fixture()
    result = validate(ts, lar)
    assert "S303" in {x["edit"] for x in result["not_run"]}
    assert "S305" in {x["edit"] for x in result["not_run"]}
    assert not result["findings"]
    result = validate(ts, lar, registered_lei="11111111111111111111")
    assert any(x["edit"] == "S303" for x in result["findings"])
    ts, lar = fixture(2026)
    assert "S303" not in validate(ts, lar, 2026)["ran"]
    assert "S303" not in {x["edit"] for x in validate(ts, lar, 2026)["not_run"]}


def test_material_cross_field_findings_and_year_rules():
    ts, lar = fixture()
    lar[3], lar[10], lar[11], lar[71], lar[94] = "NA", "3", "20260101", "", "1111"
    result = validate(ts, lar)
    assert {"V610", "V619", "V671", "V695"} <= {x["edit"] for x in result["findings"]}
    ts, lar = fixture(2026)
    lar[94] = "1111"
    assert "V695" not in {x["edit"] for x in validate(ts, lar, 2026)["findings"]}


def test_score_exemption_needs_independent_evidence():
    ts, lar = fixture()
    for pos in (62, 63, 64, 66):
        lar[pos - 1] = "1111"
    result = validate(ts, lar)
    assert len([x for x in result["findings"] if x["edit"] == "evidence"]) == 4
    result = validate(ts, lar, exempt_fields_by_line={2: {62, 63, 64, 66}})
    assert not any(x["edit"] in {"evidence", "V710"} for x in result["findings"])


def test_bad_layout_does_not_claim_edits_ran():
    result = validate_fig("1|2\n", load_guide(REFERENCE, 2026), reference_dir=REFERENCE)
    assert result["ran"] == []
    assert result["findings"][0]["edit"] == "layout"


def test_transmittal_postal_codes_and_unquoted_pipe_parsing():
    ts, lar = fixture()
    ts[1] = 'Example "Quoted" Name'
    for code in ("IA", "FM", "MH", "PW"):
        ts[9] = code
        result = validate_fig(
            "\r\n".join(("|".join(ts), "|".join(lar))) + "\r\n", load_guide(REFERENCE, 2027), reference_dir=REFERENCE
        )
        assert not [finding for finding in result["findings"] if finding["edit"] in {"V604", "layout"}]
    ts[9] = "ZZ"
    assert any(finding["edit"] == "V604" and finding["fields"] == [10] for finding in validate(ts, lar)["findings"])


def test_ordinary_ages_scores_and_amount_are_not_enum_or_exemption_codes():
    ts, lar = fixture()
    for pos, value in {10: "1111", 55: "38", 56: "41", 62: "740", 63: "690", 64: "1", 66: "2"}.items():
        lar[pos - 1] = value
    findings = validate(ts, lar)["findings"]
    assert not [f for f in findings if f["edit"] in {"layout", "evidence"}]


def test_counts_do_not_parse_unicode_or_unbounded_integers():
    ts, lar = fixture()
    for count in ("²", "9" * 5000):
        ts[12] = count
        assert any(f["edit"] == "S304" for f in validate(ts, lar)["findings"])


def test_originated_uli_comparison_ignores_case():
    ts, lar = fixture()
    ts[12] = "2"
    lar[10] = "1"
    other = lar.copy()
    other[2] = other[2].lower()
    text = "\n".join("|".join(row) for row in (ts, lar, other))
    result = validate_fig(text, load_guide(REFERENCE, 2027), reference_dir=REFERENCE)
    assert any(f["edit"] == "S306" for f in result["findings"])


def test_cost_pair_edits_and_exemption_evidence_for_both_editions():
    for year in (2026, 2027):
        ts, lar = fixture(year)
        lar[10] = "1"
        for costs, fees, expected in (
            ("Exempt", "Exempt", set()),
            ("Exempt", "NA", {"V712"}),
            ("100", "200", {"V672", "V673"}),
            ("-1", "", {"V672", "V673"}),
            ("100", "NA", set()),
            ("NA", "200", set()),
        ):
            lar[72], lar[73] = costs, fees
            result = validate(ts, lar, year, exempt_fields_by_line={2: {73, 74}})
            assert {f["edit"] for f in result["findings"]} & {"V672", "V673", "V712"} == expected
            assert {"V672", "V673", "V712"} <= set(result["ran"])
        lar[72], lar[73] = "Exempt", "Exempt"
        result = validate(ts, lar, year)
        assert {f["fields"][0] for f in result["findings"] if f["edit"] == "evidence"} == {73, 74}


@pytest.mark.parametrize("year", [2026, 2027])
def test_hmda_fig_cost_field_validity_edits_distinguish_empty_zero_and_not_applicable(year):
    ts, lar = fixture(year)
    assert {"V674", "V675", "V676", "V677", "V678"} <= set(validate(ts, lar, year)["ran"])
    lar[10] = "1"
    lar[72:79] = ["0", "NA", "0", "", "", "0", "24"]
    lar[82] = "24"
    assert not validate(ts, lar, year)["findings"]
    lar[74:79] = ["", "0", "-0.01", "", "25"]
    findings = {f["edit"] for f in validate(ts, lar, year)["findings"]}
    assert {"V674", "V675", "V676", "V677", "V678"} <= findings
    lar[10] = "3"
    lar[74:79] = ["0", "", "", "6.5", "NA"]
    findings = {f["edit"] for f in validate(ts, lar, year)["findings"]}
    assert {"V674", "V675", "V676", "V677"} <= findings
    assert "V678" not in findings


@pytest.mark.parametrize(("year", "equal_is_finding"), [(2026, True), (2027, False)])
def test_hmda_fig_cost_quality_editions_and_points_limit(year, equal_is_finding):
    ts, lar = fixture(year)
    lar[9], lar[10] = "1000", "1"
    lar[72:77] = ["150.00", "NA", "150", "150", ""]
    result = validate(ts, lar, year)
    assert {"Q615", "Q616"} <= set(result["ran"])
    assert ({f["edit"] for f in result["findings"]} & {"Q615", "Q616"}) == (
        {"Q615", "Q616"} if equal_is_finding else set()
    )
    lar[72:77] = ["170.00", "NA", "150", "150.01", ""]
    result = validate(ts, lar, year)
    assert any(f["edit"] == "Q616" and f["fields"] == [10, 76] for f in result["findings"])
    assert not any(f["edit"] == "Q615" for f in result["findings"])


@pytest.mark.parametrize("year", [2026, 2027])
def test_hmda_dti_edits_preserve_relied_on_denial_and_check_nonapplicability(year):
    ts, lar = fixture(year)
    lar[79] = "35.125"
    outcome = validate(ts, lar, year)
    assert {"V679", "V680"} <= set(outcome["ran"])
    assert not any(item["edit"] in {"V679", "V680"} for item in outcome["findings"])
    lar[91] = "3"
    assert any(item["edit"] == "V679" for item in validate(ts, lar, year)["findings"])
    lar[91] = "NA"
    for pos, value in {19: "4", 33: "7", 51: "4", 25: "5", 41: "8", 52: "5"}.items():
        lar[pos - 1] = value
    assert any(item["edit"] == "V680" for item in validate(ts, lar, year)["findings"])
    lar[79] = "NA"
    assert not any(item["edit"] in {"V679", "V680"} for item in validate(ts, lar, year)["findings"])


@pytest.mark.parametrize("income", ["-13", "0", "42", "NA"])
def test_v654_accepts_signed_integer_income_and_na(income):
    ts, lar = fixture()
    lar[56] = income
    lar[91] = "NA"
    result = validate(ts, lar)
    assert "V654" in result["ran"]
    assert not any(item["edit"] == "V654" for item in result["findings"])


@pytest.mark.parametrize("income", ["-1.5", "+2", "abc", ""])
def test_v654_rejects_noninteger_income(income):
    ts, lar = fixture()
    lar[56], lar[91] = income, "NA"
    result = validate(ts, lar)
    assert any(item["edit"] == "V654" for item in result["findings"])


def test_v654_requires_na_for_affordable_multifamily_units():
    ts, lar = fixture()
    lar[56], lar[91] = "-13", "3"
    assert any(item["edit"] == "V654" for item in validate(ts, lar)["findings"])


def test_state_county_prefix_conflict_is_visible_without_claiming_full_v716():
    ts, lar = fixture()
    lar[14], lar[16] = "IA", "17017"
    result = validate(ts, lar)
    assert any(item["edit"] == "V716-prefix" for item in result["findings"])
    assert "V716" not in result["ran"]
    assert any(item["edit"] == "V716" for item in result["not_run"])
    lar[16] = "19153"
    assert not any(item["edit"] == "V716-prefix" for item in validate(ts, lar)["findings"])
    lar[14], lar[16] = "NA", "17017"
    assert not any(item["edit"] == "V716-prefix" for item in validate(ts, lar)["findings"])


def test_missing_state_reference_reports_partial_check_not_run(tmp_path):
    import shutil

    shutil.copy(REFERENCE / "hmda_fig_published_edits.json", tmp_path)
    ts, lar = fixture()
    text = "|".join(ts) + "\n" + "|".join(lar) + "\n"
    result = validate_fig(text, load_guide(REFERENCE, 2027), reference_dir=tmp_path)
    assert any(item["edit"] == "V716-prefix" for item in result["not_run"])
    assert any(item["edit"] == "V716" for item in result["not_run"])


def test_signed_income_does_not_allow_negative_other_numeric_fields():
    from los.reports.hmda_fig_format import _check_cell

    guide = load_guide(REFERENCE, 2027)
    units = next(field for field in guide.fields[2] if field.number == 91)
    assert _check_cell(2, units, ("-3", ""))[0] == ""
