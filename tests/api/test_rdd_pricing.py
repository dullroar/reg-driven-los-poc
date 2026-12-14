"""Pinned FHFA source selection for the HPML limit."""

import pytest

from los.errors import FactError
from los.services.valuation import _fhfa_limit


@pytest.mark.parametrize(
    ("year", "county", "amount"),
    [(2026, "01001", "832750"), (2026, "15003", "1249125"), (2027, "01001", "855400"), (2027, "15003", "1283100")],
)
def test_fhfa_county_rows(year, county, amount):
    assert _fhfa_limit(year, county, 1)[0] == amount


def test_unknown_county_is_not_a_baseline():
    with pytest.raises(FactError):
        _fhfa_limit(2027, "00000", 1)


@pytest.mark.operation("valuations.select_hpml_limit")
def test_limit_operation_resolves_source_and_denies_generic_write(api, db_path):
    from tests.api.test_decisions import set_fact

    set_fact(db_path, "collateral", "s01-col-1", "county_fips", "15003")
    priced = api.post(
        "/credit-requests/s01-cr-1/pricing",
        {"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        "u-officer",
    )
    assert priced.status_code == 200, priced.text
    path = "/credit-requests/s01-cr-1/hpml-limit"
    assert api.post(path, {"collateral_id": "s01-col-1"}, "u-officer").status_code == 403
    selected = api.post(path, {"collateral_id": "s01-col-1"}, "u-comp")
    assert selected.status_code == 200, selected.text
    assert selected.json()["fact_id"] > 0
    forged = api.post(
        "/entities/credit_request/s01-cr-1/facts",
        {"values": {"hpml_limit_evidence": "{}"}, "source": "document"},
        "u-comp",
    )
    assert forged.status_code == 422
