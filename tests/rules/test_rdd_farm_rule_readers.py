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


def test_ar10_dated_settings_change_decisions_and_hold_outside_window():
    from datetime import date

    from tests.rules.test_ar10 import ENTITY, RURAL_HOME, context, direct_proof, pm, run

    ownership = {
        "majority_percent": "50",
        "majority_operator": "gt",
        "minority_min_percent": "25",
        "minority_operator": "ge",
        "minority_throughput_percent": "20",
        "throughput_operator": "ge",
    }
    extension = {"entity_throughput_percent": "20", "borrower_output_percent": "50", "operator": "ge"}
    cases = [
        (
            "elig.farm_related_service.income_share",
            Decimal("50"),
            Decimal("60"),
            lambda: context(
                **ENTITY, furnishes_farm_related_services="Y", farm_related_service_income_share=Decimal("0.55")
            ),
            lambda r: r.details.get("finance_scope"),
            "all_farm_related_activities",
            "service_activities_only",
        ),
        (
            "elig.rural_area.population",
            2500,
            2000,
            lambda: context(collateral=RURAL_HOME),
            lambda r: r.outcome,
            "rural_home",
            "ineligible",
        ),
        (
            "elig.processing_marketing.ownership",
            ownership,
            {**ownership, "majority_percent": "60"},
            lambda: context(**ENTITY, **pm(ownership="0.55", throughput="0.01")),
            lambda r: r.outcome,
            "processing_marketing",
            "ineligible",
        ),
        (
            "elig.processing_marketing.direct_extension",
            extension,
            {**extension, "entity_throughput_percent": "30"},
            lambda: context(**ENTITY, **pm(direct="Y"), pm_direct_extension_assessment=direct_proof()),
            lambda r: r.outcome,
            "processing_marketing",
            "ineligible",
        ),
    ]
    for target, active, changed, make_context, extract, expected, mutated in cases:
        ctx = make_context()
        ctx.binding_status = lambda: "matched"
        selected = {target: active, "elig.processing_marketing.ownership": ownership}
        selected[target] = active
        day = date(2026, 12, 7)

        def setting(key, **kwargs):
            assert kwargs["selector"] == "event_date"
            if (key == target and day != date(2026, 12, 7)) or key not in selected:  # noqa: B023
                return None
            return SimpleNamespace(value=selected[key])  # noqa: B023

        ctx.setting = setting
        assert extract(run(ctx)) == expected
        selected[target] = changed
        assert extract(run(ctx)) == mutated
        day = date(2026, 12, 8)
        result = run(ctx)
        assert result.outcome == "indeterminate"
        assert any(target in fact for fact in result.missing_facts)
        day = date(2026, 12, 7)
        del selected[target]
        assert run(ctx).outcome == "indeterminate"


def test_d05_policy_rows_hold_missing_and_unrecognized_values():
    from los.rules.ar12_territory import _D05_VALUES, _d05_policies

    class Policies:
        def __init__(self):
            self.values = dict(_D05_VALUES)

        def setting(self, key, **kwargs):
            assert kwargs == {"unit": "none", "selector": "event_date", "value_type": "text"}
            value = self.values.get(key)
            return None if value is None else SimpleNamespace(value=value)

    ctx = Policies()
    assert all(_d05_policies(ctx).values())
    for key, original in _D05_VALUES.items():
        ctx.values[key] = "unsupported"
        assert _d05_policies(ctx)[key] is None
        del ctx.values[key]
        assert _d05_policies(ctx)[key] is None
        ctx.values[key] = original


def test_d05_matched_outside_path_holds_and_preserves_pre_adoption():
    from los.rules.ar12_territory import _D05_VALUES, _legal_result
    from los.rules.base import Result

    class Context:
        state = "active"
        missing = None

        def binding_status(self):
            return "matched"

        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            return SimpleNamespace(status=self.state, bundle_id="bundle")

        def setting(self, key, **kwargs):
            if key == self.missing:
                return None
            return SimpleNamespace(value=_D05_VALUES[key], bundle_id="bundle")

        def fact(self, *args, **kwargs):
            return None

    ctx = Context()
    legal = SimpleNamespace(
        value={
            "fdic_purchase": "separate notice and subsequent financing conditions",
            "headquarters_and_operations_inside_partial_outside": "notice_to_all_similar_credit_institutions",
            "headquarters_outside_partial_inside": "concurrence_of_similar_credit_institutions",
            "wholly_outside": "policy authorization, no significant shift, concurrence, designation and monitoring",
        }
    )

    def candidate():
        return Result("notice_required", details={})

    result = _legal_result(ctx, "app", legal, candidate())
    assert result.outcome == "notice_required"
    assert result.details["d05_review"]["status"] == "review_required"
    assert "application:app:territory_review" in result.details["d05_review"]["missing_facts"]
    for key in _D05_VALUES:
        ctx.missing = key
        assert any(
            key in fact for fact in _legal_result(ctx, "app", legal, candidate()).details["d05_review"]["missing_facts"]
        )
    ctx.missing = None
    ctx.state = "before_adoption"
    assert "d05_review" not in _legal_result(ctx, "app", legal, candidate()).details


def test_d15_policy_holds_separate_other_needs_and_pre_adoption():
    from los.rules.ar11_scope_of_financing import _D15_POLICIES, _d15_policy_holds

    class Context:
        state = "active"
        missing = None
        changed = None

        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            return SimpleNamespace(status=self.state, bundle_id="bundle")

        def setting(self, key, **kwargs):
            if key == self.missing:
                return None
            value = "unsupported" if key == self.changed else _D15_POLICIES[key]
            return SimpleNamespace(value=value, bundle_id="bundle")

    ctx = Context()
    holds = _d15_policy_holds(ctx, "app", False)
    assert any("aggregate_measure" in item for item in holds)
    assert any("independent_measure_judgment" in item for item in holds)
    assert not any("other_needs" in item for item in holds)
    holds = _d15_policy_holds(ctx, "app", True)
    assert any("repayment_source" in item for item in holds)
    assert any("other_needs_cap" in item for item in holds)
    for key in _D15_POLICIES:
        ctx.missing = key
        assert any(key in item for item in _d15_policy_holds(ctx, "app", True))
        ctx.missing = None
        ctx.changed = key
        assert any(key in item for item in _d15_policy_holds(ctx, "app", True))
        ctx.changed = None
    ctx.state = "before_adoption"
    assert _d15_policy_holds(ctx, "app", True) == []


def test_d07_policy_candidate_holds_without_complete_inventory():
    from los.rules.ar14_ybs import _D07_POLICIES, _d07_review

    class Context:
        state = "active"
        missing = None

        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            return SimpleNamespace(status=self.state, bundle_id="bundle")

        def setting(self, key, **kwargs):
            name = key.rsplit(".", 1)[-1]
            if name == self.missing:
                return None
            unit, kind, expected = _D07_POLICIES[name]
            assert kwargs == {"unit": unit, "selector": "origination_date", "value_type": kind}
            return SimpleNamespace(value=expected if expected is not None else Decimal("5"), bundle_id="bundle")

        def verified_ybs_owner_inventory(self, request):
            return None

        def fact(self, *args):
            return "legal_entity"

    ctx = Context()
    result = _d07_review(ctx, ["entity"], "request")
    assert result["status"] == "review_required"
    assert "party:entity:complete_owner_inventory_and_complex_structure_review" in result["missing_facts"]
    for key in _D07_POLICIES:
        ctx.missing = key
        assert any(key in item for item in _d07_review(ctx, ["entity"], "request")["missing_facts"])
    ctx.state = "before_adoption"
    assert _d07_review(ctx, ["entity"], "request")["status"] == "before_adoption"


def test_d06_policy_review_active_missing_mutated_and_pre_adoption():
    from los.rules.ar14_ybs import _D06_POLICIES, _d06_review

    class Context:
        state = "active"
        missing = None
        changed = None

        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            return SimpleNamespace(status=self.state, bundle_id="bundle", selected=self.setting(key, **kwargs))

        def setting(self, key, **kwargs):
            assert kwargs == {"unit": "none", "selector": "origination_date", "value_type": "text"}
            name = key.rsplit(".", 1)[-1]
            if name == self.missing:
                return None
            return SimpleNamespace(
                value="unsupported" if name == self.changed else _D06_POLICIES[name], bundle_id="bundle"
            )

    ctx = Context()
    result = _d06_review(ctx)
    assert result["status"] == "review_required"
    assert "ybs:signed_normal_year_assessment" in result["missing_facts"]
    assert "ybs:unique_income_reconciliation" in result["missing_facts"]
    for name in _D06_POLICIES:
        ctx.missing = name
        assert any(name in item for item in _d06_review(ctx)["missing_facts"])
        ctx.missing = None
        ctx.changed = name
        assert any(name in item for item in _d06_review(ctx)["missing_facts"])
        ctx.changed = None
    ctx.state = "before_adoption"
    assert _d06_review(ctx) == {"status": "before_adoption", "missing_facts": []}


def test_d16_policy_and_base_date_require_independent_evidence():
    from datetime import date

    from los.rules.ar15_lending_limit import _D16_POLICIES, _d16_review

    class Context:
        as_of = date(2027, 3, 3)
        state = "active"
        missing = None
        base_date = "2027-02-28"

        def matched_release(self):
            return "bundle"

        def policy_adoption(self, key, **kwargs):
            name = key.rsplit(".", 1)[-1]
            selected = None if self.missing == name else SimpleNamespace(value=_D16_POLICIES[name], bundle_id="bundle")
            return SimpleNamespace(status=self.state, bundle_id="bundle", selected=selected)

        def setting(self, key, **kwargs):
            return SimpleNamespace(value=self.base_date, bundle_id="bundle")

    ctx = Context()
    result = _d16_review(ctx, "app")
    assert result["status"] == "review_required"
    assert "application:app:signed_finance_reconciliation" in result["missing_facts"]
    assert "application:app:unique_portfolio_evidence" in result["missing_facts"]
    for name in _D16_POLICIES:
        ctx.missing = name
        assert any(name in item for item in _d16_review(ctx, "app")["missing_facts"])
    ctx.missing = None
    ctx.base_date = "2027-01-31"
    assert any("lending_limit_base_as_of" in item for item in _d16_review(ctx, "app")["missing_facts"])
    ctx.state = "before_adoption"
    assert _d16_review(ctx, "app")["status"] == "before_adoption"


def test_matched_receipts_threshold_requires_both_independent_proofs():
    from los.rules.ar15_lending_limit import ReceiptsEvidenceMissing, _attributes

    class Context:
        binding = "matched"
        share = Decimal("0.50")

        def binding_status(self):
            return self.binding

        def fact(self, entity, identity, name):
            return "supplies_receipts_to" if name == "relationship_type" else self.share

        def param(self, name):
            return Decimal("50")

    ctx = Context()
    with pytest.raises(ReceiptsEvidenceMissing) as error:
        _attributes(ctx, "relation", True)
    assert len(error.value.references) == 2
    assert "receipts_supply_obligation_evidence" in error.value.references[0]
    assert "debt_service_dependency_evidence" in error.value.references[1]
    ctx.share = Decimal("0.49")
    assert not _attributes(ctx, "relation", True)
    ctx.binding = "legacy"
    ctx.share = Decimal("0.50")
    assert _attributes(ctx, "relation", True)


def test_d07_numeric_boundaries_and_active_producer():
    from los.rules.ar14_ybs import _d07_numeric_candidate

    thresholds = {"natural_person_limit": 5, "control_votes": Decimal("50"), "material_owner": Decimal("10")}

    def owner(votes, share, active=True):
        return ("relation", Decimal(votes), Decimal(share), active)

    assert not _d07_numeric_candidate({"a": owner("0.51", "0.0999")}, thresholds)["material_active_producer"]
    assert _d07_numeric_candidate({"a": owner("0.5001", "0.10")}, thresholds)["closely_held"]
    assert not _d07_numeric_candidate({"a": owner("0.50", "0.10")}, thresholds)["closely_held"]
    assert not _d07_numeric_candidate({"a": owner("0.51", "0.10", False)}, thresholds)["material_active_producer"]
    assert _d07_numeric_candidate({str(i): owner("0.2", "0.2") for i in range(5)}, thresholds)["closely_held"]
    assert not _d07_numeric_candidate({str(i): owner("0.1", "0.1") for i in range(6)}, thresholds)["closely_held"]


def test_d07_top_votes_independent_of_active_material_owner():
    from los.rules.ar14_ybs import _d07_numeric_candidate

    thresholds = {"natural_person_limit": 5, "control_votes": Decimal("50"), "material_owner": Decimal("10")}
    owners = {str(i): ("r", Decimal("0.12"), Decimal("0.15"), False) for i in range(5)}
    owners["active"] = ("r", Decimal("0.01"), Decimal("0.10"), True)
    result = _d07_numeric_candidate(owners, thresholds)
    assert result["closely_held"] and result["material_active_producer"]


from tests.review.test_ybs_owner_inventory import entity_rt  # noqa: E402, F401


def test_d07_verified_booked_inventory_rejects_changed_source(entity_rt):  # noqa: F811
    from datetime import timedelta

    from los.rules.ar14_ybs import _d07_review
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource
    from los.services.facts import create_row, record_facts
    from los.workflow.events import record_event
    from tests.reports.test_reports import hrt
    from tests.review.test_ybs_owner_inventory import APP, DAY, RELATION, REQUEST, SUBJECT, _observation, _save

    rt = entity_rt
    hrt.__wrapped__(rt)
    doc, statement = _observation(rt)
    _save(rt, doc, statement)
    booked = DAY + timedelta(hours=1)
    rt.clock.set(booked)
    loan = create_row(rt, "loan", by="u-officer", parents={"credit_request_id": REQUEST})
    rt.store.set("loan", loan, "consummated_at", booked, collected_by="u-officer", source="staff_observed")
    record_event(rt, APP, "EV-16", occurred_at=booked, by="u-officer")
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), DAY.date())
    result = _d07_review(ctx, [SUBJECT], REQUEST)
    assert result["inventory_status"] == "verified", result
    assert result["candidate"]["closely_held"]
    assert result["candidate"]["material_active_producer"]
    rt.clock.set(booked + timedelta(minutes=1))
    record_facts(
        rt,
        "party_relationship",
        RELATION,
        {"ownership_pct": "0.99"},
        by="u-officer",
        source="document",
        change_reason="Synthetic owner change",
    )
    assert _d07_review(ctx, [SUBJECT], REQUEST)["candidate"] is None


from tests.rules.test_farm_policy_rdd import farm  # noqa: E402, F401


def test_matched_receipts_lower_bound_keeps_both_missing_proofs(farm):  # noqa: F811
    from datetime import date

    from tests.reports.test_reports import APP, PARTY, _fact, _row
    from tests.rules.test_farm_policy_rdd import run

    _row(farm, "party", "related")
    _row(farm, "party_relationship", "receipts", from_party_id=PARTY, to_party_id="related")
    _fact(farm, "party_relationship", "receipts", "relationship_type", "supplies_receipts_to")
    _fact(farm, "party_relationship", "receipts", "receipts_share_pct", Decimal("0.50"))
    _fact(farm, "party", PARTY, "existing_exposure", Decimal("30000000.01"))
    result, _ = run(farm, "AR-15", APP, date(2027, 3, 3))
    assert result.outcome == "over_limit"
    assert result.details["total_is_lower_bound"] is True
    assert len(result.missing_facts) == 2
    assert any("receipts_supply_obligation_evidence" in item for item in result.missing_facts)
    assert any("debt_service_dependency_evidence" in item for item in result.missing_facts)


def test_d16_actual_base_date_selection_and_missing_source(farm, monkeypatch):  # noqa: F811
    from dataclasses import replace
    from datetime import date

    from los.rules.ar15_lending_limit import _d16_review
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource
    from tests.reports.test_reports import APP

    day = date(2027, 3, 3)
    original = DatabaseSource.setting
    ctx = RuleContext(DatabaseSource(farm.conn, farm.catalog, farm.params), day)
    assert not any("lending_limit_base_as_of" in item for item in _d16_review(ctx, APP)["missing_facts"])
    for value in ("2027-01-31", None):

        def altered(source, key, as_of, **kwargs):
            row = original(source, key, as_of, **kwargs)
            if key == "policy.native.lending_limit_base_as_of":
                return None if value is None or row is None else replace(row, value=value)  # noqa: B023
            return row

        monkeypatch.setattr(DatabaseSource, "setting", altered)
        ctx = RuleContext(DatabaseSource(farm.conn, farm.catalog, farm.params), day)
        assert any("lending_limit_base_as_of" in item for item in _d16_review(ctx, APP)["missing_facts"])


def test_brr_missing_secondary_market_facts_preserves_request_scope(farm):  # noqa: F811
    """Missing sale facts do not establish the separate secondary-market exemption."""
    from los.rules.fca_rights_scope import decision_scope
    from los.rules.sources import DatabaseSource
    from tests.reports.test_reports import APP, CR, _determine, _fact

    assert DatabaseSource(farm.conn, farm.catalog, farm.params).binding_status() == "matched"
    _determine(farm, "AR-10", APP, "farmer_rancher_aquatic")
    assert decision_scope(farm, APP, CR).state == "covered"
    _fact(farm, "credit_request", CR, "fca_lending_authority", "rural_home_613_3030")
    assert decision_scope(farm, APP, CR).state == "excluded"
