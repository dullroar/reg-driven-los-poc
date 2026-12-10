"""32 CFR 232.3(f)(2)(ii)-(iii): a documented same-asset purchase only."""

from datetime import date
from decimal import Decimal

from los.rules.ar21_mla_coverage import mla_coverage
from los.rules.base import DictSource, RuleContext
from los.rules.mla_asset_purchase_draft import snapshot


class Source(DictSource):
    events = []

    def mla_draft_events(self, app, request, as_of):
        return self.events


def make(*, extra=False):
    facts = {
        ("credit_request", "R"): {"requested_amount": Decimal("25000.00")},
        ("collateral_link", "L"): {"lien_position": 1},
        ("collateral", "C"): {"collateral_type": "equipment"},
        ("purpose_allocation", "P"): {
            "amount": Decimal("25000.00"),
            "use_of_proceeds": "machinery_equipment",
            "property_improved_or_acquired": "C",
        },
    }
    children = {("credit_request", "R", "collateral_link"): ["L"], ("credit_request", "R", "purpose_allocation"): ["P"]}
    parents = {("credit_request", "R", "application"): "A", ("collateral_link", "L", "collateral"): "C"}
    src = Source(facts, children, parents, {}, {("AR-01", "R"): "consumer"})
    scope = snapshot(RuleContext(src, date(2027, 3, 1)), "R")
    payload = {
        "credit_request_id": "R",
        "collateral_link_id": "L",
        "collateral_id": "C",
        "purchase_date": "2027-02-28",
        "purchase_price": "30000.00",
        "cash_out": False,
        "purpose": "personal_property_purchase",
        "scope_snapshot": scope,
        "source_reference": "Fictional purchase agreement",
    }
    src.events = [{"id": 1, "kind": "mla_purchase_attested_draft", "payload": payload}]
    return src, payload


def test_mla_asset_purchase_same_item_proven():
    src, _ = make()
    result = mla_coverage(RuleContext(src, date(2027, 3, 1)), "R")
    assert result.outcome == "not_covered" and result.details["basis"] == "purchased_secured_property"


def test_mla_asset_purchase_cash_out_wrong_link_or_stale_stays_review():
    for change in (
        {"cash_out": True},
        {"collateral_id": "OTHER"},
        {"collateral_link_id": "OTHER"},
        {"purchase_date": "2028-01-01"},
        {"scope_snapshot": {}},
        {"purchase_price": "20000.00"},
    ):
        src, payload = make()
        payload.update(change)
        assert mla_coverage(RuleContext(src, date(2027, 3, 1)), "R").outcome == "indeterminate"
