"""The forms that the catalog drives, the fact history and the why page."""

import pytest

from los.web.forms import fields_for, form_values, input_kind, split_fields
from tests.web.conftest import sign_in

PARTY = "/e/party/s01-party-1"
REQUEST = "/e/credit_request/s01-cr-1"


@pytest.fixture
def officer(client, user_with):
    sign_in(client, user_with("loan_officer"))
    return client


def _description(attrs):
    return {
        "attributes": [
            {
                "attribute": name,
                "label": name,
                "help": "",
                "type": type_name,
                "obligation_class": cls,
                "codes": [{"code": "a", "label": "A"}],
                "spec_ids": ["AR-05"],
            }
            for name, type_name, cls in attrs
        ]
    }


@pytest.mark.parametrize(
    ("type_name", "kind", "step"),
    [
        ("Text", "text", None),
        ("Money", "number", "0.01"),
        ("Rate", "number", "0.001"),
        ("Ratio", "number", "0.0001"),
        ("Int", "number", "1"),
        ("Date", "date", None),
        ("Tri", "tri", None),
        ("Bool", "bool", None),
        ("Code", "select", None),
        ("Record", "json", None),
    ],
)
def test_input_kind_for_each_type(type_name, kind, step):
    assert input_kind(type_name) == kind
    [item] = fields_for(_description([("x", type_name, "M")]), {"facts": {}})
    assert item.kind == kind
    assert item.step == step


def test_tri_has_three_choices():
    [item] = fields_for(_description([("x", "Tri", "M")]), {"facts": {}})
    assert [code for code, _ in item.options] == ["Y", "N", "Unknown"]


def test_derived_field_is_read_only():
    [item] = fields_for(_description([("x", "Text", "D")]), {"facts": {"x": {"value": "v"}}})
    assert item.editable is False
    assert item.value == "v"


def test_form_values_keeps_posted_text():
    assert form_values({"v_a": " 1 ", "source": "document"}) == {"a": "1"}


def test_edit_page_shows_fields_with_links(officer):
    page = officer.get(f"{PARTY}/edit")
    assert page.status_code == 200
    assert 'name="v_legal_name"' in page.text
    assert "/why/party/date_of_birth" in page.text
    assert "/e/party/s01-party-1/date_of_birth/history" in page.text
    assert 'name="change_reason"' in page.text


def test_bad_money_gives_error_at_field_and_writes_nothing(officer):
    page = officer.post(
        f"{REQUEST}/edit",
        data={"v_requested_amount": "twelve", "source": "document", "change_reason": "test"},
    )
    assert page.status_code == 422
    assert "field-error" in page.text
    assert "Traceback" not in page.text
    assert "250000.00" in officer.get(REQUEST).text


def test_change_with_no_reason_is_refused(officer):
    page = officer.post(f"{PARTY}/edit", data={"v_legal_name": "Changed Name", "source": "document"})
    assert page.status_code == 422
    assert "Rowan Meadowbrook" in officer.get(PARTY).text
    assert "Changed Name" not in officer.get(PARTY).text


def test_change_then_history_shows_two_versions(officer):
    saved = officer.post(
        f"{PARTY}/edit",
        data={"v_legal_name": "Second Name", "source": "document", "change_reason": "correction"},
    )
    assert saved.status_code == 303
    assert saved.headers["location"] == PARTY
    history = officer.get(f"{PARTY}/legal_name/history")
    assert history.status_code == 200
    assert "Rowan Meadowbrook" in history.text
    assert "Second Name" in history.text
    assert "correction" in history.text
    assert history.text.count("<tr") == 3  # header and two versions


def test_why_page_shows_requirement_row(officer):
    page = officer.get("/why/party/date_of_birth")
    assert page.status_code == 200
    assert "Requirements" in page.text


def test_split_fields_by_group():
    description = _description([("a", "Text", "M"), ("b", "Text", "M"), ("c", "Id", "E")])
    for item, group in zip(description["attributes"], ("first", "later", "system"), strict=True):
        item["group"] = group
    first, later = split_fields(fields_for(description, {}))
    assert ([f.attribute for f in first], [f.attribute for f in later]) == (["a"], ["b"])


def test_split_fields_shows_all_when_no_field_is_first():
    first, later = split_fields(fields_for(_description([("a", "Text", "M"), ("b", "Text", "M")]), {}))
    assert ([f.attribute for f in first], later) == (["a", "b"], [])


def test_edit_page_groups_the_fields_and_shows_the_class_in_words(officer):
    page = officer.get(f"{REQUEST}/edit").text
    before, _, more = page.partition('<details class="more-fields"')
    assert 'name="v_requested_amount"' in before
    assert 'name="v_note_amount"' in more
    assert 'name="v_credit_request_id"' not in page
    assert ">Legal requirement</span>" in page


def test_edit_page_opens_more_fields_that_have_a_value(officer):
    saved = officer.post(
        f"{REQUEST}/edit",
        data={"v_prepayment_terms": "no penalty", "source": "document", "change_reason": "test"},
    )
    assert saved.status_code == 303
    page = officer.get(f"{REQUEST}/edit").text
    assert '<details class="more-fields" open>' in page
    assert 'value="no penalty"' in page


def test_restricted_entity_gives_404(officer, user_with, client):
    assert officer.get("/e/monitoring_information/x").status_code == 404
    assert officer.get("/e/monitoring_information/x/edit").status_code == 404
    assert officer.get("/why/monitoring_information/sex").status_code == 404
    for role in ("compliance_officer", "admin"):
        try:
            user = user_with(role)
        except LookupError:
            continue
        sign_in(client, user)
        assert client.get("/e/monitoring_information/x").status_code == 404


def test_page_needs_sign_in(client):
    assert client.get(PARTY).status_code == 303
