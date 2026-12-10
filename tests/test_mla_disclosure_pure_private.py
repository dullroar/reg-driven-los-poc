from datetime import datetime

from los.services.mla_disclosure_assessment import Evidence, assess


def stamp(text):
    return datetime.fromisoformat(text)


AT = stamp("2027-03-01T12:00:00-06:00")


def written(**kwargs):
    fields = dict(
        kind="written",
        request_id="R",
        recipient_id="P",
        terms_version="T1",
        occurred_at=stamp("2027-03-01T09:00:00-06:00"),
        evidence_id="W",
        source_kind="actual",
        retainable=True,
        mapr_statement=True,
        payment_description=True,
        placed_number="800-555-0100",
    )
    return Evidence(**(fields | kwargs))


def oral(**kwargs):
    fields = dict(
        kind="oral_in_person",
        request_id="R",
        recipient_id="P",
        terms_version="T1",
        occurred_at=stamp("2027-03-01T10:00:00-06:00"),
        evidence_id="O",
        source_kind="actual",
        mapr_statement=True,
        payment_description=True,
    )
    return Evidence(**(fields | kwargs))


def phone(**kwargs):
    fields = dict(
        kind="oral_tollfree",
        request_id="R",
        recipient_id="P",
        terms_version="T1",
        occurred_at=stamp("2027-03-01T10:00:00-06:00"),
        evidence_id="TEL",
        source_kind="actual",
        mapr_statement=True,
        payment_description=True,
        number_placement="written_disclosure",
        placement_evidence_id="W",
        toll_free=True,
        number="800-555-0100",
        available_from=stamp("2027-03-01T10:00:00-06:00"),
        reasonable_duration=True,
        available_through=stamp("2027-03-01T11:00:00-06:00"),
    )
    return Evidence(**(fields | kwargs))


def test_mla_disclosure_in_person_needs_both_and_no_fixed_wait():
    assert assess("R", "P", "T1", AT, [written(), oral()]).status == "met"
    assert assess("R", "P", "T1", AT, [written()]).status == "review"
    close = oral(occurred_at=AT)
    assert assess("R", "P", "T1", AT, [written(), close]).status == "met"


def test_mla_disclosure_stale_wrong_recipient_and_fiction_never_clear():
    assert assess("R", "P", "T1", AT, [written(terms_version="old"), oral()]).status == "review"
    assert assess("R", "P", "T1", AT, [written(recipient_id="OTHER"), oral()]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), oral(request_id="OTHER")]).status == "review"
    assert assess("R", "P", "T1", AT, [written(source_kind="simulation"), oral()]).status == "review"


def test_mla_disclosure_late_or_incomplete_are_not_met():
    late = oral(occurred_at=stamp("2027-03-01T12:00:01-06:00"))
    assert assess("R", "P", "T1", AT, [written(), late]).status != "met"
    assert assess("R", "P", "T1", AT, [written(retainable=False), oral()]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), oral(payment_description=None)]).status == "review"


def test_mla_disclosure_no_call_tollfree_needs_specific_placement_and_availability():
    assert assess("R", "P", "T1", AT, [written(), phone()]).status == "met"
    assert assess("R", "P", "T1", AT, [written(), phone(placement_evidence_id=None)]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), phone(number_placement="website")]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), phone(placement_evidence_id="WRONG")]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), phone(reasonable_duration=None)]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), phone(available_from=AT.replace(hour=11))]).status == "review"


def test_mla_disclosure_tollfree_must_match_directed_written_instrument():
    assert assess("R", "P", "T1", AT, [written(placed_number="800-555-0199"), phone()]).status == "review"
    application = Evidence(
        kind="directed_application",
        request_id="R",
        recipient_id="P",
        terms_version="T1",
        occurred_at=stamp("2027-03-01T08:00:00-06:00"),
        evidence_id="A",
        source_kind="actual",
        placed_number="800-555-0100",
        directed_for_application=True,
    )
    proof = phone(number_placement="directed_application", placement_evidence_id="A")
    assert assess("R", "P", "T1", AT, [written(), application, proof]).status == "met"
    assert assess("R", "P", "T1", AT, [written(), proof]).status == "review"


def test_mla_disclosure_future_claims_and_unscoped_evidence_are_not_proof():
    future = phone(available_through=stamp("2027-03-02T11:00:00-06:00"))
    assert assess("R", "P", "T1", AT, [written(), future]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), future], as_of=stamp("2027-03-03T11:00:00-06:00")).status == "met"
    assert assess("R", "P", "T1", None, [written(), oral()]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), oral(evidence_id="W")]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), oral(source_kind="simulation")]).status == "review"
    assert assess("R", "P", "T1", AT, [written(), oral()]).regulation_z_assessed is False
