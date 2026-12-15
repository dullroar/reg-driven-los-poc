"""Checks for the dated rural home portfolio inputs."""

from decimal import Decimal
from types import SimpleNamespace

import pytest

from los.rules.ar11_scope_of_financing import _rural_home_cap
from los.rules.base import MissingFact

CAP = "elig.rural_home.direct_lender_portfolio_cap"
EXISTING = "policy.native.rural_home_loans_outstanding"
BASE = "policy.native.outstanding_loans_prior_fye"


class RuralContext:
    def __init__(self):
        self.values = {CAP: Decimal("15"), EXISTING: Decimal("140"), BASE: Decimal("1000")}
        self.reads = []

    def binding_status(self):
        return "matched"

    def setting(self, key, **kwargs):
        self.reads.append((key, kwargs))
        value = self.values.get(key)
        return None if value is None else SimpleNamespace(value=value)

    def children(self, *args):
        return ["request"]

    def fact(self, entity, entity_id, name, default=None):
        return Decimal("10") if name == "requested_amount" else default


@pytest.mark.parametrize("key,value", [(CAP, "14"), (EXISTING, "141"), (BASE, "999")])
def test_rural_cap_checked_values_change_outcome_and_missing_holds(key, value):
    ctx = RuralContext()
    assert _rural_home_cap(ctx, "app").outcome == "not_applicable"
    assert {key for key, _ in ctx.reads} == {CAP, EXISTING, BASE}
    assert dict(ctx.reads)[CAP] == {"unit": "percent", "selector": "event_date", "value_type": "decimal"}
    assert dict(ctx.reads)[EXISTING] == {"unit": "USD", "selector": "effective_date", "value_type": "decimal"}
    assert dict(ctx.reads)[BASE] == dict(ctx.reads)[EXISTING]
    ctx.values[key] = Decimal(value)
    assert _rural_home_cap(ctx, "app").outcome == "portfolio_cap_exceeded"
    del ctx.values[key]
    with pytest.raises(MissingFact) as exc:
        _rural_home_cap(ctx, "app")
    assert key in exc.value.reference
