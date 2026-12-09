"""Repairs of walk findings that need a proof of their own."""

import re

from los.db.connection import connect
from los.operations import call_operation, open_session

from .conftest import sign_in

APP = "/applications/s01-app-1"


def run(db_path, user, name, **parts):
    with open_session(db_path) as session:
        outcome = call_operation(session, user, name, **parts)
    assert outcome.ok, outcome.data
    return outcome.data


def new_application(db_path) -> str:
    return run(db_path, "u-officer", "applications.create", body={"channel": "in_person"})["application_id"]


def add_party(db_path, app, role, name=None, party_id=None):
    party = {"party_id": party_id} if party_id else {"party": {"party_kind": "individual", "legal_name": name}}
    body = {**party, "role": role, "liability": "none", "signs_note": False}
    return run(db_path, "u-officer", "applications.add_party", path={"application_id": app}, body=body)


def add_minimum(db_path, app):
    add_party(db_path, app, "applicant", party_id="s01-party-1")
    body = {
        "facts": {"requested_amount": "100.00"},
        "purposes": [
            {"use_of_proceeds": "purchase_dwelling", "purpose_class": "personal_family_household", "amount": "100.00"}
        ],
    }
    run(db_path, "u-officer", "applications.add_credit_request", path={"application_id": app}, body=body)


def test_the_compliance_specialist_has_a_link_to_the_parameters(client):
    sign_in(client, "u-comp")
    assert 'href="/admin/parameters"' in client.get("/reports").text


def test_the_page_of_a_determination_links_to_the_lineage(client, db_path):
    conn = connect(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " evaluated_at) VALUES ('AR-07', '1', 'credit_request', 's01-cr-1', 'applies', '{}',"
            " '2027-03-01T09:00:00-06:00')"
        )
        conn.commit()
        found = cursor.lastrowid
    finally:
        conn.close()
    sign_in(client, "u-comp")
    page = client.get(f"{APP}/determinations/{found}")
    assert page.status_code == 200
    assert f'href="/lineage/{found}"' in page.text


def test_the_officer_and_the_representative_reach_the_decision_screen(client, db_path):
    app = new_application(db_path)
    add_minimum(db_path, app)
    run(db_path, "u-officer", "applications.mark_complete", path={"application_id": app})
    for user in ("u-officer", "u-csr"):
        sign_in(client, user)
        assert f'href="/applications/{app}/decision"' in client.get(f"/applications/{app}").text
        assert client.get(f"/applications/{app}/decision").status_code == 200


def test_the_parties_have_a_fixed_order_and_an_evaluator_is_no_recipient(client, db_path):
    app = new_application(db_path)
    add_party(db_path, app, "evaluator", party_id="inst-party-appraiser")
    add_party(db_path, app, "applicant", name="Zed Example")
    add_party(db_path, app, "applicant", name="Amy Example")
    parties = run(db_path, "u-officer", "applications.get", path={"application_id": app})["parties"]
    assert [p["role"] for p in parties] == ["applicant", "applicant", "evaluator"]
    assert [p["legal_name"] for p in parties[:2]] == ["Amy Example", "Zed Example"]
    sign_in(client, "u-officer")
    page = client.get(f"/applications/{app}").text
    choices = re.search(r'<select id="notice_recipient".*?</select>', page, flags=re.S).group(0)
    assert "Amy Example" in choices
    assert "inst-party-appraiser" not in choices


def test_a_cut_title_of_a_requirement_shows_no_part_of_a_mark(client, db_path):
    refs = "spec:AR-14,spec:EV-01"
    items = run(db_path, "u-comp", "names.resolve", query={"refs": refs})["items"]
    texts = [item["text"] for item in items]
    assert not [text for text in texts if "[" in text or "(oral" in text], texts


def test_a_reason_of_a_regime_has_no_code_in_quotation_marks(client, db_path):
    run(db_path, "u-officer", "determinations.run", path={"application_id": "s01-app-1"})
    sign_in(client, "u-comp")
    page = client.get(f"{APP}/compliance-file").text
    assert "The regime applies." in page
    assert "gives &#39;" not in page and "gives '" not in page


def test_a_notice_to_a_wrong_party_gives_one_sentence(client, db_path):
    app = new_application(db_path)
    chosen = add_party(db_path, app, "applicant", name="Amy Example")["party_id"]
    other = add_party(db_path, app, "applicant", name="Zed Example")["party_id"]
    run(
        db_path,
        "u-officer",
        "facts.record",
        path={"entity": "application", "entity_id": app},
        body={"values": {"notice_recipient_party_id": chosen}, "source": "applicant_stated"},
    )
    with open_session(db_path) as session:
        outcome = call_operation(
            session,
            "u-officer",
            "notices.send",
            path={"application_id": app, "notice_id": "N-08-LE"},
            body={"recipient_party_id": other, "method": "in_person"},
        )
    assert outcome.data["error"]["message"].startswith("The notice recipient of this application is ")


def test_an_ordered_valuation_has_no_empty_place(client, db_path):
    app = new_application(db_path)
    run(
        db_path,
        "u-officer",
        "applications.add_party",
        path={"application_id": app},
        body={"party_id": "inst-party-appraiser", "role": "evaluator", "liability": "none", "signs_note": False},
    )
    request = run(
        db_path,
        "u-officer",
        "applications.add_credit_request",
        path={"application_id": app},
        body={
            "facts": {"requested_amount": "100000.00", "credit_form": "closed_end", "product_id": "rural_home"},
            "purposes": [
                {
                    "use_of_proceeds": "purchase_dwelling",
                    "amount": "100000.00",
                    "purpose_class": "personal_family_household",
                }
            ],
        },
    )["credit_request_id"]
    collateral = run(
        db_path,
        "u-officer",
        "applications.add_collateral",
        path={"credit_request_id": request},
        body={"collateral": {"collateral_type": "dwelling_1_4", "state": "IA"}, "link": {"lien_position": "1"}},
    )["collateral_id"]
    run(
        db_path,
        "u-officer",
        "valuations.order",
        path={"collateral_id": collateral},
        body={"evaluator_party_id": "inst-party-appraiser"},
    )
    sign_in(client, "u-officer")
    page = client.get(f"/applications/{app}/collateral/{collateral}/valuations").text
    text = " ".join(page.split())
    assert "Kind: Not recorded" in text
    assert "Completed: Not recorded" in text
