import sqlite3
from types import SimpleNamespace

from los.reports.hmda_fig_property_values import property_cells


def runtime():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE collateral_link (id TEXT, credit_request_id TEXT, collateral_id TEXT)")
    conn.execute("INSERT INTO collateral_link VALUES ('link', 'request', 'property')")
    return SimpleNamespace(conn=conn)


def cells(facts, *, link="link"):
    return property_cells(runtime(), "request", link, "property", lambda rt, entity, ident, attr: facts.get(attr))


def test_selected_site_built_and_structured_address():
    actual = cells(
        {
            "construction_method": "site_built",
            "residential_units": 1,
            "state": "IA",
            "address": {"line1": "1 Main St", "line2": "Unit 2", "city": "Ames", "state": "IA", "postal_code": "50010"},
        }
    )
    assert actual == {
        "8": ["1", ""],
        "89": ["3", ""],
        "90": ["5", ""],
        "91": ["1", ""],
        "92": ["NA", ""],
        "13": ["1 Main St Unit 2", ""],
        "14": ["Ames", ""],
        "15": ["IA", ""],
        "16": ["50010", ""],
    }


def test_conflict_omits_address_and_unknowns_do_not_imply_units():
    actual = cells({"construction_method": "site_built", "state": "IA", "address": {"state": "NE", "city": "Omaha"}})
    assert actual == {"8": ["1", ""], "89": ["3", ""], "90": ["5", ""]}
    assert cells({"construction_method": "site_built"}, link="foreign") == {}


def test_manufactured_land_interest_does_not_prove_secured_property_type():
    assert cells({"construction_method": "manufactured", "manufactured_home_land_interest": "paid_leasehold"}) == {
        "8": ["2", ""],
        "90": ["3", ""],
    }
