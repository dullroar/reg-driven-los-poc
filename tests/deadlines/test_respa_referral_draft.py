from datetime import UTC, datetime, timedelta

from los.deadlines.respa_referral_draft import assess

T = datetime(2027, 3, 1, 15, tzinfo=UTC)


def referral():
    return dict(
        application_id="A1",
        request_id="R1",
        referral_id="REF1",
        recipient_id="P1",
        provider_id="V1",
        referred_at=T,
        covered="covered",
        affiliated=True,
        required_use=False,
        referrer="other",
    )


def delivery(when=T):
    return dict(
        application_id="A1",
        request_id="R1",
        referral_id="REF1",
        recipient_id="P1",
        provider_id="V1",
        delivered_at=when,
        event_id="E1",
        communication_id="C1",
        content_hash="sha256:123",
        template="N-18",
        separate_paper=True,
        relationship_disclosed=True,
        charge_estimate_disclosed=True,
    )


def test_respa_referral_exact_and_replay():
    assert assess(referral(), [delivery()]).status == "met"
    assert assess(referral(), [delivery(), delivery(T + timedelta(days=1))]).status == "met"
    assert assess(referral(), [delivery(T + timedelta(seconds=1))]).status == "late"
    for key in ("request_id", "recipient_id", "provider_id", "referral_id"):
        assert assess(referral(), [{**delivery(), key: "other"}]).status == "open"


def test_respa_referral_delivery_and_content_not_guessed():
    for key in ("event_id", "communication_id", "content_hash"):
        assert assess(referral(), [{**delivery(), key: None}]).status == "review"
    assert assess(referral(), [{**delivery(), "template": "N-08-LE"}]).status == "review"
    assert assess(referral(), [{**delivery(), "separate_paper": False}]).status == "review"
    assert assess({**referral(), "affiliated": None}, []).status == "review"
    assert assess({**referral(), "covered": "exempt"}, []).status == "not_applicable"


def test_respa_required_use_and_unverified_gfe_are_separate():
    r = {**referral(), "referrer": "lender", "required_use": True, "applied_at": T - timedelta(days=1)}
    assert assess(r, [delivery(T - timedelta(hours=1))]).status == "review"
    assert assess(r, [delivery(T - timedelta(days=1))]).status == "met"
    r = {**referral(), "referrer": "lender", "gfe_at": T + timedelta(hours=1)}
    assert assess(r, [delivery(T + timedelta(minutes=30))]).status == "review"
    assert assess({**r, "referrer": "broker"}, [delivery(T + timedelta(minutes=30))]).status == "late"
