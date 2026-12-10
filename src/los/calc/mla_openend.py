"""Narrow no-balance participation-fee assessment; no MAPR calculation."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


@dataclass(frozen=True)
class Peer:
    creditor_id: str
    fee_kind: str
    annual_fee: Decimal
    card_balances: Decimal
    observed_in_three_years: bool
    source: str


@dataclass(frozen=True)
class CardProof:
    is_credit_card: bool | None
    home_secured: bool | None
    periodic_rate: bool | None
    bona_fide: bool | None
    source: str
    peers: tuple[Peer, ...]


@dataclass(frozen=True)
class Result:
    status: str
    mapr: None = None
    reason: str = ""


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _money(value):
    return (
        isinstance(value, Decimal)
        and value.is_finite()
        and value >= 0
        and value.adjusted() <= 20
        and value.as_tuple().exponent >= -2
    )


def assess(
    *,
    open_end,
    no_balance,
    mapr_uncomputable,
    participation_total,
    annual_total_source,
    annual_inventory_complete,
    other_fees_present,
    card_proof=None,
):
    """Assess a documented annual total and the narrow no-balance alternatives.

    All facts, fee identity, periods and referenced sources require a trusted adapter.
    The comparable-creditor approach is only one route to reasonableness.
    """
    review = Result("review", reason="More documented scope or fee evidence is needed.")
    if open_end is not True or no_balance is not True or mapr_uncomputable is not True:
        return review
    if other_fees_present is True:
        return Result("prohibited_under_no_balance_rule", reason="Another fee was imposed in the cycle.")
    if (
        other_fees_present is not False
        or annual_inventory_complete is not True
        or not _text(annual_total_source)
        or not _money(participation_total)
    ):
        return review
    if participation_total <= Decimal("100"):
        return Result("permitted_under_no_balance_rule")
    p = card_proof
    if not isinstance(p, CardProof):
        return review
    if p.is_credit_card is False or p.home_secured is True or p.periodic_rate is True or p.bona_fide is False:
        return Result("prohibited_under_no_balance_rule")
    if (
        p.is_credit_card is not True
        or p.home_secured is not False
        or p.periodic_rate is not False
        or p.bona_fide is not True
        or not _text(p.source)
        or not isinstance(p.peers, tuple)
        or len(p.peers) < 5
    ):
        return review
    identities = set()
    for peer in p.peers:
        if (
            not isinstance(peer, Peer)
            or not _text(peer.creditor_id)
            or peer.creditor_id in identities
            or peer.fee_kind != "participation"
            or not _money(peer.annual_fee)
            or not _money(peer.card_balances)
            or peer.card_balances < Decimal("3000000000")
            or peer.observed_in_three_years is not True
            or not _text(peer.source)
        ):
            return review
        identities.add(peer.creditor_id)
    total_peers = sum((Fraction(peer.annual_fee) for peer in p.peers), Fraction(0))
    if Fraction(participation_total) * len(p.peers) > total_peers:
        return review
    return Result("permitted_under_card_exception")
