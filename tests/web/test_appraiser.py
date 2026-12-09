"""The appraiser desk, and the valuation page of the application (F-09, F-10, requirement 053)."""

import pytest

from los.operations import all_operations
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text

all_operations()  # registers the loaders and the event types before the fixture loads the data

OFFICER = "u-officer"
APPRAISER = "u-appraiser"
APPRAISER_PARTY = "inst-party-appraiser"
BASE = "/applications/s01-app-1/collateral/s01-col-1/valuations"
FORM = {
    "valuation_kind": "appraisal",
    "value": "275000.00",
    "value_basis": "as_is",
    "effective_date": "2027-02-26",
    "report_date": "2027-03-01",
    "approaches": ["sales_comparison", "cost"],
    "approaches_excluded_reason": "The property has no rent.",
    "credential": "state_certified",
    "credential_state": "IA",
    "interior_inspection": "Y",
    "independence_attestation": "true",
    "no_target_value_certification": "true",
}


def add_evaluator(client) -> None:
    sign_in(client, OFFICER)
    data = {"party_id": APPRAISER_PARTY, "a_role": "evaluator", "a_liability": "none", "a_signs_note": "false"}
    response = client.post("/applications/s01-app-1/parties/existing", data={**data, "source": "staff_observed"})
    assert response.status_code == 303, response.text


def order(client) -> str:
    add_evaluator(client)
    response = client.post(f"{BASE}/order", data={"evaluator_party_id": APPRAISER_PARTY})
    assert response.status_code == 303, response.text
    return client.get(BASE).text.split('id="valuation-', 1)[1].split('"', 1)[0]


def test_the_list_of_evaluators_holds_only_evaluators(client):
    sign_in(client, OFFICER)
    empty = client.get(BASE).text
    assert "<option" not in empty.split("Order a valuation", 1)[1].split("</section>", 1)[0]
    assert "with the role Evaluator" in visible_text(empty)
    add_evaluator(client)
    choices = client.get(BASE).text.split('id="evaluator_party_id"', 1)[1].split("</select>", 1)[0]
    assert "Prairie Benchmark Appraisal LLC" in choices
    assert "Rowan Meadowbrook" not in choices


@pytest.mark.spec("053")
def test_the_appraiser_completes_an_appraisal_on_the_desk(client):
    valuation_id = order(client)
    sign_in(client, APPRAISER)
    assert 'href="/appraiser"' in client.get("/").text
    desk = client.get("/appraiser")
    assert desk.status_code == 200, desk.text
    assert f'href="/appraiser/{valuation_id}"' in desk.text
    form = client.get(f"/appraiser/{valuation_id}")
    assert form.status_code == 200, form.text
    assert "250,000" not in form.text and "250000" not in form.text

    refused = client.post(
        f"/appraiser/{valuation_id}", data={k: v for k, v in FORM.items() if k != "no_target_value_certification"}
    )
    assert refused.status_code == 422
    assert "12 CFR 614.4250(a)(7)" in visible_text(refused.text)
    assert 'value="275000.00"' in refused.text  # the entry stays on the form

    done = client.post(f"/appraiser/{valuation_id}", data=FORM)
    assert done.status_code == 303, done.text
    after = visible_text(client.get(f"/appraiser/{valuation_id}").text)
    assert "275,000.00 USD" in after
    assert "Record the value" not in after
    assert client.get("/applications/s01-app-1").status_code == 403


def test_another_role_cannot_open_the_desk(client):
    sign_in(client, OFFICER)
    assert client.get("/appraiser").status_code == 403
    assert 'href="/appraiser"' not in client.get("/").text


def test_an_order_of_another_party_is_not_on_the_desk(client):
    sign_in(client, APPRAISER)
    assert client.get("/appraiser/nothing").status_code == 404


def test_the_card_names_the_evaluator_and_marks_the_relied_value(client, user_with):
    valuation_id = order(client)
    card = visible_text(client.get(BASE).text)
    assert "Prairie Benchmark Appraisal LLC" in card
    assert "Value:" not in card  # the valuation is not complete
    assert "relies on this valuation" not in card and "Rely on this valuation" not in card
    assert "Record the value" in card

    sign_in(client, APPRAISER)
    assert client.post(f"/appraiser/{valuation_id}", data=FORM).status_code == 303
    sign_in(client, user_with("underwriter"))
    before = visible_text(client.get(BASE).text)
    assert "275,000.00 USD" in before and "Record the value" not in before
    assert client.post(f"{BASE}/{valuation_id}/rely-on").status_code == 303
    assert "Relied on" in visible_text(client.get(BASE).text)

    sign_in(client, OFFICER)
    assert "Record the value" not in client.get(BASE).text  # only the appraiser records an appraisal


def test_an_order_shows_not_recorded_for_a_missing_fact_and_the_whole_credential(client):
    add_evaluator(client)
    valuation_id = order(client)
    sign_in(client, APPRAISER)
    page = client.get(f"/appraiser/{valuation_id}").text
    assert "<dt>Acres</dt><dd>Not recorded</dd>" in page
    client.post(
        f"/appraiser/{valuation_id}", data={**FORM, "credential_state": "IA", "credential_expiry": "2028-12-31"}
    )
    done = client.get(f"/appraiser/{valuation_id}").text
    assert "<dt>Credential issuer</dt><dd>IA</dd>" in done
    assert "Credential expiry date" in done
