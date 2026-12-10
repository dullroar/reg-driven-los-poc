"""Tests of the catalog loader: the real catalog, each load failure and the extra folders."""

from pathlib import Path

import pytest

from los.catalog import CatalogError, load_catalog

REAL = Path(__file__).resolve().parent.parent / "data" / "reference"

ENTITIES = (
    "entity,parents,spec_section,restricted,description\nparty,,3.1,N,A party\nrestricted_thing,party_id,3.8,Y,R\n"
)
ATTRIBUTES = "entity,attribute,type,code_set,obligation_class,spec_id,spec_section,label,help\n"
CODES = "code_set,code,label,external_scheme,external_code,sort_order,spec_section\n"


def make(tmp_path, attributes="", codes="", entities=ENTITIES):
    (tmp_path / "entities.csv").write_text(entities, encoding="utf-8")
    (tmp_path / "attributes.csv").write_text(ATTRIBUTES + attributes, encoding="utf-8")
    (tmp_path / "code_sets.csv").write_text(CODES + codes, encoding="utf-8")
    return tmp_path


def test_real_catalog_loads():
    catalog = load_catalog(REAL)
    assert catalog.entity("monitoring_information").restricted is True
    assert catalog.entity("party").restricted is False
    assert catalog.entity("party_relationship").parents == ("from_party_id", "to_party_id")
    # 27 base entities, 3 process records, 7 B01 credit-structure entities, and the RESPA referral.
    assert len(catalog.entities()) == 38
    assert catalog.entity("credit_enhancement").parents == ("credit_request_id",)
    assert catalog.entity("credit_risk_assessment").parents == ("credit_request_id",)
    assert catalog.entity("hvcre_reclassification").parents == ("credit_request_id",)
    assert catalog.entity("mortgage_originator_involvement").parents == ("credit_request_id",)
    assert catalog.entity("originating_office").parents == ("originating_institution_id",)
    assert catalog.entity("loan_officer_originator_profile").parents == ()
    assert catalog.entity("originating_institution").parents == ()
    assert catalog.entity("respa_referral").parents == ("credit_request_id",)
    legal_name = catalog.attribute("party", "legal_name")
    assert legal_name.type == "Text"
    assert legal_name.spec_ids == ("003",)
    assert {a.attribute for a in catalog.attributes("address")} >= {"address_type", "line1", "county_fips"}


@pytest.mark.spec("028")
def test_application_has_the_two_assigned_users(catalog):
    for name in ("assigned_officer_user_id", "assigned_csr_user_id"):
        attribute = catalog.attribute("application", name)
        assert (attribute.type, attribute.spec_ids) == ("Id", ("028",))
        assert attribute.label and attribute.help


@pytest.mark.spec("001")
def test_application_number_is_a_derived_attribute(catalog):
    attribute = catalog.attribute("application", "application_number")
    assert (attribute.type, attribute.obligation_class, attribute.spec_ids) == ("Text", "D", ("001",))
    assert attribute.label and attribute.help


@pytest.mark.spec("173", "174")
def test_decision_and_pricing_record_the_report_that_they_used(catalog):
    expected = {
        ("credit_decision", "credit_reports_used"): ("Record", ("173",)),
        ("pricing_terms", "used_credit_report_id"): ("Id", ("174",)),
        ("pricing_terms", "used_credit_score_id"): ("Id", ("174",)),
    }
    for (entity, name), (type_name, spec_ids) in expected.items():
        attribute = catalog.attribute(entity, name)
        assert (attribute.type, attribute.spec_ids) == (type_name, spec_ids)
        assert attribute.label and attribute.help


@pytest.mark.spec("042")
def test_decision_has_a_basis_and_a_narrative(catalog):
    expected = {
        ("credit_decision", "decision_basis"): ("Code", "M"),
        ("credit_decision", "credit_narrative"): ("Text", "M"),
        # The analyst-authored draft is evidence; its dedicated operation controls writes.
        ("application", "credit_narrative"): ("Text", "E"),
    }
    for (entity, name), (type_name, obligation_class) in expected.items():
        attribute = catalog.attribute(entity, name)
        assert (attribute.type, attribute.obligation_class) == (type_name, obligation_class)
        assert "042" in attribute.spec_ids and attribute.label and attribute.help
    assert [v.code for v in catalog.codes("credit_decision.decision_basis")] == ["scored", "judgmental"]


@pytest.mark.spec("DL-R3")
def test_preprinted_waiver_is_a_catalog_code(catalog):
    assert catalog.has_code("document.document_type", "preprinted_waiver_form")


def test_real_catalog_codes():
    catalog = load_catalog(REAL)
    assert catalog.has_code("Tri", "Unknown")
    assert not catalog.has_code("Tri", "maybe")
    assert not catalog.has_code("NoSuchSet", "x")
    assert [v.code for v in catalog.codes("Tri")] == ["Y", "N", "Unknown"]
    taken = {v.code: v for v in catalog.codes("ActionTaken")}
    assert taken["denied"].external_scheme == "hmda"
    assert taken["denied"].external_code == "3"
    assert len(catalog.codes("AppStatus")) == 16


def test_real_catalog_every_code_attribute_has_values():
    catalog = load_catalog(REAL)
    for entity in catalog.entities():
        for attribute in catalog.attributes(entity.entity):
            if attribute.type == "Code":
                assert catalog.codes(attribute.code_set), f"{entity.entity}.{attribute.attribute}"


def test_unknown_names_raise_key_error(tmp_path):
    catalog = load_catalog(make(tmp_path))
    with pytest.raises(KeyError):
        catalog.entity("nothing")
    with pytest.raises(KeyError):
        catalog.attribute("party", "nothing")
    with pytest.raises(KeyError):
        catalog.codes("nothing")


def test_small_fixture_loads(tmp_path):
    attributes = "party,kind,Code,Kind,M,004 005,3.1,Kind,Help\n"
    codes = "Kind,a,A,,,2,3.1\nKind,b,B,,,1,3.1\n"
    catalog = load_catalog(make(tmp_path, attributes, codes))
    assert catalog.attribute("party", "kind").spec_ids == ("004", "005")
    assert [v.code for v in catalog.codes("Kind")] == ["b", "a"]


def test_unknown_type_fails(tmp_path):
    with pytest.raises(CatalogError, match="unknown type Str"):
        load_catalog(make(tmp_path, "party,name,Str,,M,,3.1,Name,Help\n"))


def test_code_without_code_set_fails(tmp_path):
    with pytest.raises(CatalogError, match="needs a code set"):
        load_catalog(make(tmp_path, "party,kind,Code,,M,,3.1,Kind,Help\n"))


def test_code_with_unknown_code_set_fails(tmp_path):
    with pytest.raises(CatalogError, match="unknown code set Missing"):
        load_catalog(make(tmp_path, "party,kind,Code,Missing,M,,3.1,Kind,Help\n"))


def test_bad_class_fails(tmp_path):
    with pytest.raises(CatalogError, match="class must be M, E, D or O"):
        load_catalog(make(tmp_path, "party,name,Text,,X,,3.1,Name,Help\n"))


def test_duplicate_attribute_fails(tmp_path):
    rows = "party,name,Text,,M,,3.1,Name,Help\nparty,name,Text,,M,,3.1,Name,Help\n"
    with pytest.raises(CatalogError, match="defined two times"):
        load_catalog(make(tmp_path, rows))


def test_unknown_entity_fails(tmp_path):
    with pytest.raises(CatalogError, match="unknown entity"):
        load_catalog(make(tmp_path, "ghost,name,Text,,M,,3.1,Name,Help\n"))


def test_duplicate_code_fails(tmp_path):
    with pytest.raises(CatalogError, match="defined two times"):
        load_catalog(make(tmp_path, codes="Kind,a,A,,,1,3.1\nKind,a,A,,,2,3.1\n"))


def test_wrong_columns_fail(tmp_path):
    make(tmp_path)
    (tmp_path / "attributes.csv").write_text("entity,attribute\nparty,name\n", encoding="utf-8")
    with pytest.raises(CatalogError, match="the columns must be"):
        load_catalog(tmp_path)


def test_missing_file_fails(tmp_path):
    with pytest.raises(CatalogError, match="the file is missing"):
        load_catalog(tmp_path)


def test_extra_folders_are_read(tmp_path):
    make(tmp_path, "party,kind,Code,Kind,M,,3.1,Kind,Help\n", "Kind,a,A,,,1,3.1\n")
    (tmp_path / "attributes.d").mkdir()
    (tmp_path / "code_sets.d").mkdir()
    (tmp_path / "attributes.d" / "x01.csv").write_text(
        ATTRIBUTES + "party,extra,Code,Extra,O,,3.1,Extra,Help\n", encoding="utf-8"
    )
    (tmp_path / "code_sets.d" / "x01.csv").write_text(CODES + "Extra,z,Z,,,1,3.1\n", encoding="utf-8")
    catalog = load_catalog(tmp_path)
    assert catalog.has_code("Extra", "z")
    assert catalog.attribute("party", "extra").obligation_class == "O"


GROUPS = "entity,attribute,group\n"


def test_attribute_with_no_group_row_is_later(tmp_path):
    make(tmp_path, "party,name,Text,,M,,3.1,Name,Help\nparty,other,Text,,M,,3.1,Other,Help\n")
    assert load_catalog(tmp_path).attribute("party", "name").group == "later"
    (tmp_path / "form_groups.csv").write_text(GROUPS + "party,name,first\n", encoding="utf-8")
    catalog = load_catalog(tmp_path)
    assert catalog.attribute("party", "name").group == "first"
    assert catalog.attribute("party", "other").group == "later"


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("party,ghost,first\n", "unknown attribute"),
        ("party,name,soon\n", "the group must be first, later or system"),
        ("party,name,first\nparty,name,later\n", "defined two times"),
    ],
)
def test_bad_group_row_fails(tmp_path, rows, message):
    make(tmp_path, "party,name,Text,,M,,3.1,Name,Help\n")
    (tmp_path / "form_groups.csv").write_text(GROUPS + rows, encoding="utf-8")
    with pytest.raises(CatalogError, match=message):
        load_catalog(tmp_path)


def test_real_form_groups(catalog):
    for entity, name in (("party", "party_id"), ("credit_request", "credit_request_id")):
        assert catalog.attribute(entity, name).group == "system"
    assert catalog.attribute("collateral", "collateral_id").group == "system"
    for name in ("approved_amount", "commitment_amount", "note_amount"):
        assert catalog.attribute("credit_request", name).group == "later"
    first = {
        ("party", "party_kind"),
        ("party", "citizenship_status"),
        ("party", "owns_agricultural_land"),
        ("application_party", "role"),
        ("credit_request", "requested_amount"),
        ("purpose_allocation", "amount"),
        ("collateral", "collateral_type"),
        ("collateral_link", "lien_position"),
    }
    for entity, name in first:
        assert catalog.attribute(entity, name).group == "first", f"{entity}.{name}"


def test_duplicate_across_folder_fails(tmp_path):
    make(tmp_path, "party,name,Text,,M,,3.1,Name,Help\n")
    (tmp_path / "attributes.d").mkdir()
    (tmp_path / "attributes.d" / "x01.csv").write_text(
        ATTRIBUTES + "party,name,Text,,M,,3.1,Name,Help\n", encoding="utf-8"
    )
    with pytest.raises(CatalogError, match="defined two times"):
        load_catalog(tmp_path)
