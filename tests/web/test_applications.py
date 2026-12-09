"""The application screens: work list, intake from the browser, overview, refusals."""

import re

import pytest

import los.services.intake  # noqa: F401 - registers the loader of the event types before the fixture loads the data
import los.services.valuation  # noqa: F401
from tests.web.conftest import sign_in

PARTY = {
    "v_party_kind": "individual",
    "v_legal_name": "Casey Fieldstone",
    "v_tax_id": "000-00-0002",
    "v_tax_id_type": "ssn",
    "v_date_of_birth": "1990-01-15",
    "v_citizenship_status": "us_citizen",
    "a_role": "applicant",
    "a_liability": "primary",
    "a_signs_note": "true",
    "source": "applicant_stated",
}
REQUEST = {
    "v_requested_amount": "180000.00",
    "v_credit_form": "closed_end",
    "v_product_id": "rural_home",
    "v_term_months": "360",
    "v_payment_frequency": "monthly",
    "p0_use_of_proceeds": "purchase_dwelling",
    "p0_amount": "170000.00",
    "p0_purpose_class": "personal_family_household",
    "p1_use_of_proceeds": "purchase_dwelling",
    "p1_amount": "10000.00",
    "p1_purpose_class": "personal_family_household",
    "source": "applicant_stated",
}
COLLATERAL = {
    "v_collateral_type": "dwelling_1_4",
    "v_state": "IA",
    "v_county_fips": "19000",
    "v_has_structure": "Y",
    "v_residential_units": "1",
    "v_construction_method": "site_built",
    "v_occupancy": "principal_residence",
    "l_lien_position": "1",
    "source": "applicant_stated",
}
ADDRESS = {
    "v_address_type": "residence",
    "v_line1": "1 Field Road",
    "v_city": "Exampleton",
    "v_state": "IA",
    "v_postal_code": "50000",
    "v_county_fips": "19000",
    "source": "applicant_stated",
}
PRICING = {"v_note_rate": "6.500", "v_rate_type": "fixed", "v_rate_set_date": "2027-03-01"}


@pytest.fixture
def officer(client, user_with):
    sign_in(client, user_with("loan_officer"))
    return client


def _new_application(officer) -> str:
    response = officer.post("/applications/new", data={"v_channel": "in_person"})
    assert response.status_code == 303
    location = response.headers["location"]
    assert location.startswith("/applications/")
    return location.rsplit("/", 1)[1]


def _post_ok(officer, url, data) -> str:
    response = officer.post(url, data=data)
    assert response.status_code == 303, response.text
    return response.headers["location"]


@pytest.mark.spec("AR-05")
def test_path_from_an_empty_application_to_underwriting(officer):
    application_id = _new_application(officer)
    base = f"/applications/{application_id}"
    assert officer.get(base).status_code == 200

    _post_ok(officer, f"{base}/parties/new", PARTY)
    page = officer.get(base).text
    assert "Casey Fieldstone" in page
    party_id = page.split("/e/party/", 1)[1].split('"', 1)[0]

    _post_ok(officer, f"{base}/credit-requests/new", REQUEST)
    page = officer.get(base).text
    assert "180,000.00 USD" in page
    assert "170,000.00 USD" in page
    request_id = page.split("/e/credit_request/", 1)[1].split('"', 1)[0]

    _post_ok(officer, f"{base}/credit-requests/{request_id}/collateral/new", COLLATERAL)
    assert "first lien" in officer.get(base).text
    _post_ok(officer, f"{base}/add/party/{party_id}/address", ADDRESS)
    _post_ok(officer, f"{base}/credit-requests/{request_id}/pricing", PRICING)
    assert "Note rate: 6.500 %" in officer.get(base).text
    _post_ok(officer, f"{base}/act/intent", {"method": "in_person", "who": "Casey Fieldstone"})

    assert "Mark complete" in officer.get(base).text
    assert _post_ok(officer, f"{base}/act/complete", {}) == base
    page = officer.get(base).text
    assert "status-underwriting" in page
    assert "act-complete" not in page  # the diagram allows no completion now

    listed = officer.get("/applications").text
    assert f'href="{base}"' in listed
    assert "Casey Fieldstone" in listed


def test_purposes_that_do_not_sum_give_a_message(officer):
    application_id = _new_application(officer)
    data = {key: value for key, value in REQUEST.items() if not key.startswith("p1_")}
    page = officer.post(f"/applications/{application_id}/credit-requests/new", data=data)
    assert page.status_code == 422
    assert 'role="alert"' in page.text
    assert "Traceback" not in page.text
    assert "180000.00" in page.text  # the posted amount shows again
    assert "No credit request yet." in officer.get(f"/applications/{application_id}").text


def test_bad_value_shows_at_its_field(officer):
    application_id = _new_application(officer)
    page = officer.post(f"/applications/{application_id}/parties/new", data={**PARTY, "v_date_of_birth": "not a date"})
    assert page.status_code == 422
    assert "field-error" in page.text


def test_overview_of_seeded_application(officer):
    page = officer.get("/applications/s01-app-1")
    assert page.status_code == 200
    assert "Rowan Meadowbrook" in page.text
    assert "250,000.00 USD" in page.text
    assert "s01-cr-1" in page.text
    assert "s01-col-1" in page.text


def test_work_list_shows_seeded_application(officer):
    page = officer.get("/applications")
    assert "s01-app-1" in page.text
    assert "Rowan Meadowbrook" in page.text
    assert officer.get("/applications?status=denied").text.count("s01-app-1") == 0


def test_no_button_for_a_transition_that_the_diagram_does_not_allow(officer):
    # The seeded application is in `inquiry`: it can not be marked complete or incomplete.
    page = officer.get("/applications/s01-app-1").text
    assert "act-complete" not in page
    assert "act-incomplete" not in page
    assert "act-withdraw" in page
    base = f"/applications/{_new_application(officer)}"
    _post_ok(officer, f"{base}/act/withdraw", {})
    after = officer.get(base).text
    for act in ("act-complete", "act-incomplete", "act-withdraw"):
        assert act not in after
    refused = officer.post(f"{base}/act/withdraw", data={})
    assert refused.status_code == 409
    assert "Traceback" not in refused.text


def test_incomplete_and_items_supplied(officer):
    base = f"/applications/{_new_application(officer)}"
    _post_ok(officer, f"{base}/act/incomplete", {"missing_items": "proof of income"})
    page = officer.get(base).text
    assert "status-incomplete" in page
    assert "Items supplied" in page
    _post_ok(officer, f"{base}/act/supplied", {})
    assert "status-received" in officer.get(base).text


def test_add_existing_party_by_search(officer):
    base = f"/applications/{_new_application(officer)}"
    found = officer.get(f"{base}/parties/new?q=meadow")
    assert "Rowan Meadowbrook" in found.text
    data = {
        "party_id": "s01-party-1",
        "a_role": "co_borrower",
        "a_liability": "primary",
        "a_signs_note": "true",
        "source": "applicant_stated",
    }
    _post_ok(officer, f"{base}/parties/existing", data)
    assert "Rowan Meadowbrook" in officer.get(base).text


def test_valuation_order_and_rely_on(officer, user_with):
    base = "/applications/s01-app-1/collateral/s01-col-1/valuations"
    assert "No valuation yet." in officer.get(base).text
    _post_ok(officer, f"{base}/order", {"evaluator_party_id": "inst-party-appraiser"})
    page = officer.get(base).text
    valuation_id = page.split('id="valuation-', 1)[1].split('"', 1)[0]
    assert "/rely-on" not in page  # a loan officer does not choose the value that the decision relies on
    sign_in(officer, user_with("underwriter"))  # the user who analyses the credit chooses the value
    _post_ok(officer, f"{base}/{valuation_id}/rely-on", {})
    assert "the decision relies on this valuation" in officer.get(base).text


def _parts(page: str) -> tuple[set[str], set[str]]:
    """The names of the visible inputs of the entry form: before the part "More fields", and in it."""
    form = page.split('class="entity-form"', 1)[1].split("</form>", 1)[0]
    before, _, more = form.partition('<details class="more-fields"')
    names = re.compile(r'<(?:input(?![^>]*type="hidden")|select|textarea)[^>]*?\sname="([^"]+)"')
    return set(names.findall(before)), set(names.findall(more))


@pytest.mark.parametrize("form", ["parties/new", "credit-requests/new"])
def test_entry_form_shows_15_fields_or_fewer_at_first(officer, form):
    page = officer.get(f"/applications/{_new_application(officer)}/{form}").text
    before, more = _parts(page)
    assert 0 < len(before) <= 15, sorted(before)
    assert more
    assert "<summary>More fields</summary>" in page
    assert '<details class="more-fields">' in page  # closed when no field of it has a value


def test_party_form_asks_for_no_id_and_for_no_value_that_it_cannot_save(officer):
    before, more = _parts(officer.get(f"/applications/{_new_application(officer)}/parties/new").text)
    assert {"v_legal_name", "v_party_kind", "a_role", "a_liability", "a_signs_note"} <= before
    assert "v_contact_points" in more
    assert not {"v_party_id", "a_signing_authority_evidence", "a_required_by_creditor"} & (before | more)


def test_credit_request_form_puts_the_later_amounts_in_more_fields(officer):
    before, more = _parts(officer.get(f"/applications/{_new_application(officer)}/credit-requests/new").text)
    assert {"v_requested_amount", "p0_amount", "p2_use_of_proceeds"} <= before
    assert {"v_approved_amount", "v_commitment_amount", "v_note_amount"} <= more
    assert "v_credit_request_id" not in before | more


def test_post_with_errors_keeps_the_values_and_opens_more_fields(officer):
    base = f"/applications/{_new_application(officer)}"
    data = {key: value for key, value in REQUEST.items() if not key.startswith("p1_")}
    page = officer.post(f"{base}/credit-requests/new", data={**data, "v_prepayment_terms": "none after 5 years"})
    assert page.status_code == 422
    assert '<details class="more-fields" open>' in page.text
    assert 'value="none after 5 years"' in page.text
    assert 'value="180000.00"' in page.text


def test_obligation_class_shows_in_words_on_a_yes_no_field(officer):
    page = officer.get(f"/applications/{_new_application(officer)}/parties/new").text
    field = page.split('id="f-v_owns_agricultural_land"', 1)[1].split('class="links"', 1)[0]
    assert "Legal requirement" in field


def test_unknown_application_is_404_and_needs_sign_in(officer, client):
    assert officer.get("/applications/nothing").status_code == 404
    client.cookies.clear()
    assert client.get("/applications").status_code == 303
