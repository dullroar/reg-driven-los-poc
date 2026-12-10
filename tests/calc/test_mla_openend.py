from decimal import Decimal as D

from los.calc.mla_openend import CardProof, Peer, assess


def peer(i, fee="120"):
    return Peer(str(i), "participation", D(fee), D("3000000000"), True, "peer-source-" + str(i))


def card(**changes):
    data = dict(
        is_credit_card=True,
        home_secured=False,
        periodic_rate=False,
        bona_fide=True,
        source="card-record",
        peers=tuple(peer(i) for i in range(5)),
    )
    return CardProof(**(data | changes))


def decide(total, **kwargs):
    return assess(
        open_end=True,
        no_balance=True,
        mapr_uncomputable=True,
        participation_total=D(total),
        annual_total_source="ledger",
        annual_inventory_complete=True,
        other_fees_present=False,
        **kwargs,
    )


def test_mla_openend_at60_exact_annual_limits_without_invented_mapr():
    assert decide("100.00").status == "permitted_under_no_balance_rule"
    out = decide("100.01", card_proof=card(is_credit_card=False))
    assert out.status == "prohibited_under_no_balance_rule"
    assert out.mapr is None


def test_mla_openend_no_blanket_exemption_and_good_card_safe_harbor():
    assert decide("100.01").status == "review"
    assert decide("100.01", card_proof=card()).status == "permitted_under_card_exception"
    assert decide("100.01", card_proof=card(home_secured=True)).status == "prohibited_under_no_balance_rule"
    assert decide("100.01", card_proof=card(bona_fide=False)).status == "prohibited_under_no_balance_rule"
    assert decide("100.01", card_proof=card(peers=tuple(peer(1) for _ in range(5)))).status == "review"
    assert decide("100.01", card_proof=card(peers=tuple(peer(i, "100") for i in range(5)))).status == "review"


def test_mla_openend_other_fees_and_missing_inputs_stay_conservative():
    assert (
        assess(
            open_end=True,
            no_balance=True,
            mapr_uncomputable=True,
            participation_total=D("0"),
            annual_total_source="ledger",
            annual_inventory_complete=True,
            other_fees_present=True,
        ).status
        == "prohibited_under_no_balance_rule"
    )
    assert (
        assess(
            open_end=True,
            no_balance=True,
            mapr_uncomputable=True,
            participation_total=D("NaN"),
            annual_total_source="ledger",
            annual_inventory_complete=True,
            other_fees_present=False,
        ).status
        == "review"
    )
    assert (
        assess(
            open_end=True,
            no_balance=False,
            mapr_uncomputable=False,
            participation_total=D("0"),
            annual_total_source="ledger",
            annual_inventory_complete=True,
            other_fees_present=False,
        ).status
        == "review"
    )


def test_mla_openend_requires_explicit_openend_scope():
    out = assess(
        open_end=None,
        no_balance=True,
        mapr_uncomputable=True,
        participation_total=D("100"),
        annual_total_source="ledger",
        annual_inventory_complete=True,
        other_fees_present=False,
    )
    assert out.status == "review"
