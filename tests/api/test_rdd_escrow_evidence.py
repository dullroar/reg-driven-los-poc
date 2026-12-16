"""D09 evidence acts are scoped attestations, not legal exemption decisions."""

import json

from tests.api.test_reports import ADMIN, COMPLIANCE, CR, OFFICER, sql

APP = "s01-app-1"
ASSESS = "hpml_escrow_exception_assessment"
APPROVAL = "hpml_escrow_exception_approval"
UNDERWRITER = "u-uw1"


def clock(api, when):
    result = api.post("/clock", {"now": when}, ADMIN)
    assert result.status_code == 200, result.text


def fact(api, entity, key, values, *, user=OFFICER, **options):
    return api.post(f"/entities/{entity}/{key}/facts", {"values": values, "source": "document", **options}, user)


def document(api, *, app=APP, digest="a" * 64):
    result = api.post(
        "/documents", {"application_id": app, "document_type": "other", "source": "Synthetic source"}, OFFICER
    )
    assert result.status_code == 200, result.text
    doc = result.json()["document_id"]
    result = fact(api, "document", doc, {"effective_date": "2026-12-31", "hash": digest})
    assert result.status_code == 200, result.text
    return doc


def prepare(api):
    clock(api, "2027-03-03T09:00:00-07:00")
    result = fact(api, "credit_request", CR, {"expected_closing_date": "2027-03-20"})
    assert result.status_code == 200, result.text
    doc1 = document(api, digest="a" * 64)
    clock(api, "2027-03-03T09:01:00-07:00")
    doc2 = document(api, digest="b" * 64)
    clock(api, "2027-03-03T09:02:00-07:00")
    return doc1, doc2


def assessment(doc):
    return {
        "application_id": APP,
        "request_id": CR,
        "selected_exception": "small_creditor",
        "event_date": "2027-03-20",
        "document_id": doc,
        "source_date": "2026-12-31",
        "source_vintage": 2026,
        "observed_at": "2027-03-03T09:02:00-07:00",
        "reason": "Synthetic assessment",
    }


def save(api, key, value, document_id, *, user, day="2027-03-03", **options):
    return fact(
        api,
        "credit_request",
        CR,
        {key: json.dumps(value)},
        user=user,
        as_of_date=day,
        supporting_document_id=document_id,
        **options,
    )


def approve(doc, prior_id):
    return {
        "application_id": APP,
        "request_id": CR,
        "selected_exception": "small_creditor",
        "assessment_fact_id": prior_id,
        "document_id": doc,
        "reviewed_at": "2027-03-03T09:03:00-07:00",
        "reason": "Synthetic independent review",
    }


def test_d09_two_actors_policy_evidence_and_exact_replay(api):
    doc1, doc2 = prepare(api)
    before = sql(api, "SELECT COUNT(*) FROM determination", fetch=True)[0][0]
    first = save(api, ASSESS, assessment(doc1), doc1, user=UNDERWRITER)
    assert first.status_code == 200, first.text
    fact1 = first.json()["facts"][ASSESS]
    assert fact1["collected_by"] == UNDERWRITER and fact1["verification_status"] == "stated"
    assert fact1["value"]["evidence_status"] == "attested_only"
    assert {x["row_id"] for x in fact1["value"]["policy_rows"]} == {
        "d09-default-exemption",
        "d09-independent-exception-support",
    }
    assert (
        save(api, ASSESS, assessment(doc1), doc1, user=UNDERWRITER).json()["facts"][ASSESS]["fact_id"]
        == fact1["fact_id"]
    )
    clock(api, "2027-03-03T09:03:00-07:00")
    second = save(api, APPROVAL, approve(doc2, fact1["fact_id"]), doc2, user=COMPLIANCE)
    assert second.status_code == 200, second.text
    fact2 = second.json()["facts"][APPROVAL]
    assert fact2["collected_by"] == COMPLIANCE and fact2["value"]["assessment_author"] == UNDERWRITER
    assert fact2["value"]["reviewer_role"] == "compliance" and fact2["value"]["evidence_status"] == "attested_only"
    assert (
        save(api, APPROVAL, approve(doc2, fact1["fact_id"]), doc2, user=COMPLIANCE).json()["facts"][APPROVAL]["fact_id"]
        == fact2["fact_id"]
    )
    after = sql(api, "SELECT COUNT(*) FROM determination", fetch=True)[0][0]
    assert before == after


def test_wrong_scope_document_and_authority_hold(api):
    doc1, doc2 = prepare(api)
    body = assessment(doc1)
    for name, value in (
        ("application_id", "wrong"),
        ("request_id", "wrong"),
        ("selected_exception", "qm"),
        ("source_vintage", 2027),
        ("source_date", "2026-12-30"),
        ("event_date", "2027-03-21"),
    ):
        assert save(api, ASSESS, {**body, name: value}, doc1, user=UNDERWRITER).status_code == 422
    assert save(api, ASSESS, body, doc2, user=UNDERWRITER).status_code == 422
    assert save(api, ASSESS, {**body, "reviewer_role": "compliance"}, doc1, user=UNDERWRITER).status_code == 422
    assert save(api, ASSESS, body, doc1, user=OFFICER).status_code == 422
    assert save(api, ASSESS, body, doc1, user=UNDERWRITER, verification_status="verified").status_code == 422
    missing = {k: v for k, v in body.items() if k != "source_vintage"}
    assert save(api, ASSESS, missing, doc1, user=UNDERWRITER).status_code == 422
    sql(api, "INSERT INTO application (id,created_at,created_by) VALUES (?,?,?)", ("other-app", "2027-03-03", OFFICER))
    other = document(api, app="other-app")
    assert save(api, ASSESS, assessment(other), other, user=UNDERWRITER).status_code == 422


def test_independent_review_stale_assessment_and_history(api):
    doc1, doc2 = prepare(api)
    first = save(api, ASSESS, assessment(doc1), doc1, user=COMPLIANCE)
    assert first.status_code == 200, first.text
    prior_id = first.json()["facts"][ASSESS]["fact_id"]
    clock(api, "2027-03-03T09:03:00-07:00")
    assert save(api, APPROVAL, approve(doc2, prior_id), doc2, user=COMPLIANCE).status_code == 422
    assert save(api, APPROVAL, approve(doc2, prior_id), doc2, user=UNDERWRITER).status_code == 422
    assert save(api, APPROVAL, approve(doc1, prior_id), doc1, user=COMPLIANCE).status_code == 422
    changed = {**assessment(doc1), "reason": "Synthetic revised assessment", "observed_at": "2027-03-03T09:03:00-07:00"}
    revised = save(api, ASSESS, changed, doc1, user=UNDERWRITER, change_reason="Correction")
    assert revised.status_code == 200, revised.text
    new_id = revised.json()["facts"][ASSESS]["fact_id"]
    assert new_id != prior_id
    assert save(api, APPROVAL, approve(doc2, prior_id), doc2, user=COMPLIANCE).status_code == 422
    clock(api, "2027-03-03T09:04:00-07:00")
    approval = {**approve(doc2, new_id), "reviewed_at": "2027-03-03T09:04:00-07:00"}
    assert save(api, APPROVAL, approval, doc2, user=COMPLIANCE).status_code == 200
    history = api.get(f"/entities/credit_request/{CR}/facts/{ASSESS}/history", COMPLIANCE).json()["items"]
    assert [item["fact_id"] for item in history] == [prior_id, new_id] and history[0]["superseded_at"]


def test_changed_document_and_policy_date_hold(api):
    doc1, doc2 = prepare(api)
    initial = save(api, ASSESS, assessment(doc1), doc1, user=UNDERWRITER)
    assert initial.status_code == 200, initial.text
    ident = initial.json()["facts"][ASSESS]["fact_id"]
    changed = fact(api, "document", doc1, {"hash": "c" * 64}, change_reason="Replaced source")
    assert changed.status_code == 200, changed.text
    clock(api, "2027-03-03T09:03:00-07:00")
    assert save(api, APPROVAL, approve(doc2, ident), doc2, user=COMPLIANCE).status_code == 422
    clock(api, "2027-03-02T09:02:00-07:00")
    earlier = {**assessment(doc1), "observed_at": "2027-03-02T09:02:00-07:00"}
    assert (
        save(api, ASSESS, earlier, doc1, user=UNDERWRITER, day="2027-03-02", change_reason="Earlier").status_code == 422
    )


def test_superseded_assessment_leaves_prior_review_stale_and_retained(api):
    doc1, doc2 = prepare(api)
    assessed = save(api, ASSESS, assessment(doc1), doc1, user=UNDERWRITER)
    assert assessed.status_code == 200, assessed.text
    original_id = assessed.json()["facts"][ASSESS]["fact_id"]
    clock(api, "2027-03-03T09:03:00-07:00")
    first_review = save(api, APPROVAL, approve(doc2, original_id), doc2, user=COMPLIANCE)
    assert first_review.status_code == 200, first_review.text
    first_review_id = first_review.json()["facts"][APPROVAL]["fact_id"]
    clock(api, "2027-03-03T09:04:00-07:00")
    changed = {**assessment(doc1), "observed_at": "2027-03-03T09:04:00-07:00", "reason": "Updated source review"}
    revised = save(api, ASSESS, changed, doc1, user=UNDERWRITER, change_reason="Updated review")
    assert revised.status_code == 200, revised.text
    new_id = revised.json()["facts"][ASSESS]["fact_id"]
    current = api.get(f"/entities/credit_request/{CR}/facts", COMPLIANCE).json()["facts"]
    assert current[APPROVAL]["value"]["assessment_fact_id"] == original_id != new_id
    assert save(api, APPROVAL, approve(doc2, original_id), doc2, user=COMPLIANCE).status_code == 422
    clock(api, "2027-03-03T09:05:00-07:00")
    reviewed = {**approve(doc2, new_id), "reviewed_at": "2027-03-03T09:05:00-07:00"}
    second = save(api, APPROVAL, reviewed, doc2, user=COMPLIANCE, change_reason="New assessment review")
    assert second.status_code == 200, second.text
    history = api.get(f"/entities/credit_request/{CR}/facts/{APPROVAL}/history", COMPLIANCE).json()["items"]
    assert [row["fact_id"] for row in history] == [first_review_id, second.json()["facts"][APPROVAL]["fact_id"]]
    assert history[0]["superseded_at"] and history[0]["value"]["assessment_fact_id"] == original_id


def test_review_time_must_follow_assessment_and_document(api):
    doc1, doc2 = prepare(api)
    assessed = save(api, ASSESS, assessment(doc1), doc1, user=UNDERWRITER)
    assert assessed.status_code == 200, assessed.text
    prior_id = assessed.json()["facts"][ASSESS]["fact_id"]
    same_time = {**approve(doc2, prior_id), "reviewed_at": "2027-03-03T09:02:00-07:00"}
    assert save(api, APPROVAL, same_time, doc2, user=COMPLIANCE).status_code == 422
    future = {**approve(doc2, prior_id), "reviewed_at": "2027-03-03T09:05:00-07:00"}
    assert save(api, APPROVAL, future, doc2, user=COMPLIANCE).status_code == 422


def test_document_metadata_cannot_be_recorded_after_backdated_assessment(api):
    doc1, _ = prepare(api)
    updated = fact(api, "document", doc1, {"hash": "d" * 64}, change_reason="New source")
    assert updated.status_code == 200, updated.text
    backdated = {**assessment(doc1), "observed_at": "2027-03-03T09:01:30-07:00"}
    assert save(api, ASSESS, backdated, doc1, user=UNDERWRITER).status_code == 422
