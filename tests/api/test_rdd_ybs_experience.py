"""A documented experience observation does not decide YBS status."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from tests.api.test_rdd_escrow_evidence import APP, CR, UNDERWRITER, clock, document, fact

ATTRIBUTE = "ybs_experience_evidence"
PERSON = "s01-party-1"
LINK = "s01-ap-1"


def facts(api, entity, identity):
    response = api.get(f"/entities/{entity}/{identity}/facts", UNDERWRITER)
    assert response.status_code == 200, response.text
    return response.json()["facts"]


def value(api, doc, *, person=PERSON, link=LINK, previous=None):
    party = facts(api, "party", person)
    membership = facts(api, "application_party", link)
    request = facts(api, "credit_request", CR)
    return {
        "application_id": APP,
        "request_id": CR,
        "application_party_id": link,
        "subject_id": person,
        "earliest_start": "2017-03-01",
        "latest_start": "2017-03-25",
        "planned_origination_date": "2027-03-20",
        "observed_at": "2027-03-03T09:02:00-07:00",
        "document_id": doc,
        "role_fact_id": membership["role"]["fact_id"],
        "liability_fact_id": membership["liability"]["fact_id"],
        "signs_note_fact_id": membership["signs_note"]["fact_id"],
        "party_kind_fact_id": party["party_kind"]["fact_id"],
        "planned_date_fact_id": request["expected_closing_date"]["fact_id"],
        "previous_fact_id": previous,
    }


def save(api, evidence, doc, *, user=UNDERWRITER, **options):
    return fact(
        api,
        "credit_request",
        CR,
        {ATTRIBUTE: json.dumps(evidence)},
        user=user,
        as_of_date="2027-03-03",
        supporting_document_id=doc,
        **options,
    )


def prepare(api):
    clock(api, "2027-03-03T09:00:00-07:00")
    result = fact(api, "credit_request", CR, {"expected_closing_date": "2027-03-20"})
    assert result.status_code == 200, result.text
    doc = document(api)
    clock(api, "2027-03-03T09:02:00-07:00")
    return doc


@pytest.mark.operation("facts.record", "facts.get", "facts.history", "documents.record")
def test_experience_observation_is_scoped_versioned_and_not_a_classification(api):
    doc = prepare(api)
    evidence = value(api, doc)
    first = save(api, evidence, doc)
    assert first.status_code == 200, first.text
    recorded = first.json()["facts"][ATTRIBUTE]
    stored = recorded["value"]
    assert stored["earliest_start"] == "2017-03-01" and stored["latest_start"] == "2017-03-25"
    assert stored["policy_date_status"] == "planned_only" and stored["evidence_status"] == "attested_only"
    assert stored["policy_selection"]["row_id"] == "d06-experience-range-review"
    assert stored["document_versions"]["versions"]["hash"]
    assert save(api, evidence, doc).json()["facts"][ATTRIBUTE]["fact_id"] == recorded["fact_id"]
    assert "date_of_birth" not in json.dumps(stored) and "age" not in stored
    denied = save(api, evidence, doc, user="u-exam")
    assert denied.status_code == 403

    created = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {"party_kind": "individual"},
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        "u-officer",
    )
    assert created.status_code == 200, created.text
    person = created.json()["party_id"]
    link = created.json()["application_party_id"]
    other = value(api, doc, person=person, link=link, previous=recorded["fact_id"])
    second = save(api, other, doc, change_reason="New observation")
    assert second.status_code == 200, second.text
    assert second.json()["facts"][ATTRIBUTE]["value"]["subject_id"] == person
    assert save(api, evidence, doc).status_code != 200
    history = api.get(f"/entities/credit_request/{CR}/facts/{ATTRIBUTE}/history", UNDERWRITER)
    assert history.status_code == 200 and len(history.json()["items"]) == 2


def test_experience_rejects_missing_stale_cross_scope_and_invalid_dates(api):
    doc = prepare(api)
    base = value(api, doc)
    for changes in (
        {"subject_id": "ref-other"},
        {"application_id": "ref-other"},
        {"request_id": "ref-other"},
        {"role_fact_id": base["role_fact_id"] + 1},
        {"planned_date_fact_id": base["planned_date_fact_id"] + 1},
        {"previous_fact_id": 1},
        {"earliest_start": "2017-04-01"},
        {"latest_start": "2027-03-04"},
        {"observed_at": "2027-03-04T09:02:00-07:00"},
        {"document_id": "ref-missing"},
        {"application_id": {"invalid": 1}},
        {"request_id": ["invalid"]},
        {"application_party_id": {"invalid": 1}},
        {"subject_id": ["invalid"]},
        {"document_id": {"invalid": 1}},
        {"observed_at": {"invalid": 1}},
        {"earliest_start": ["invalid"]},
    ):
        response = save(api, {**base, **changes}, doc)
        if any(isinstance(item, (dict, list)) for item in changes.values()):
            assert response.status_code == 422, response.text
        else:
            assert response.status_code != 200
    unlinked = document(api, app=None, digest="b" * 64)
    assert save(api, {**base, "document_id": unlinked}, unlinked).status_code != 200
    clock(api, "2027-03-02T09:02:00-07:00")
    assert save(api, base, doc).status_code != 200


def test_experience_fact_service_checks_source_versions_offline(seeded_rt):
    from los.errors import FactError
    from los.operations import all_operations
    from los.services.facts import create_row, record_facts
    from los.workflow.events import record_event

    rt = seeded_rt
    all_operations()
    now = datetime(2027, 3, 3, 10, 2, tzinfo=ZoneInfo("America/Chicago"))
    rt.clock.set(now)
    record_facts(
        rt, "credit_request", CR, {"expected_closing_date": date(2027, 3, 20)}, by="u-officer", source="document"
    )
    doc = create_row(rt, "document", by="u-officer")
    record_facts(
        rt,
        "document",
        doc,
        {
            "document_type": "other",
            "source": "Synthetic source",
            "received_or_generated_at": now,
            "effective_date": date(2026, 12, 31),
            "hash": "a" * 64,
        },
        by="u-officer",
        source="document",
    )
    record_event(rt, APP, "application_document_recorded", by="u-officer", payload={"document_id": doc})

    def get_id(entity, identity, key):
        return rt.store.get(entity, identity, key).fact_id

    evidence = {
        "application_id": APP,
        "request_id": CR,
        "application_party_id": LINK,
        "subject_id": PERSON,
        "earliest_start": "2017-03-01",
        "latest_start": "2017-03-25",
        "planned_origination_date": "2027-03-20",
        "observed_at": now.isoformat(),
        "document_id": doc,
        "role_fact_id": get_id("application_party", LINK, "role"),
        "liability_fact_id": get_id("application_party", LINK, "liability"),
        "signs_note_fact_id": get_id("application_party", LINK, "signs_note"),
        "party_kind_fact_id": get_id("party", PERSON, "party_kind"),
        "planned_date_fact_id": get_id("credit_request", CR, "expected_closing_date"),
        "previous_fact_id": None,
    }

    def write(item):
        return record_facts(
            rt,
            "credit_request",
            CR,
            {ATTRIBUTE: item},
            by="u-uw1",
            source="document",
            as_of_date=date(2027, 3, 3),
            supporting_document_id=doc,
        )

    stored = write(evidence)[0]
    assert stored.value["policy_date_status"] == "planned_only"
    assert stored.value["policy_selection"]["row_id"] == "d06-experience-range-review"
    assert write(evidence)[0].fact_id == stored.fact_id
    with pytest.raises(FactError):
        write({**evidence, "role_fact_id": evidence["role_fact_id"] + 1})
    for field in (
        "application_id",
        "request_id",
        "application_party_id",
        "subject_id",
        "document_id",
        "observed_at",
        "earliest_start",
    ):
        with pytest.raises(FactError):
            write({**evidence, field: {"invalid": 1}})
