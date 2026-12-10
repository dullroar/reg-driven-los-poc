"""32 CFR 232.3(f)(1): primary purpose, not entity kind, controls this narrow branch."""

from datetime import date

import pytest

from los.rules.ar21_mla_coverage import mla_coverage
from los.rules.base import DictSource, RuleContext


@pytest.mark.parametrize("purpose", ["agricultural", "business_commercial"])
def test_mla_nonconsumer_primary_purpose_excludes_without_fictitious_dwelling(purpose):
    ctx = RuleContext(DictSource({}, {}, {}, {}, {("AR-01", "R1"): purpose}), date(2027, 3, 1))
    result = mla_coverage(ctx, "R1")
    assert result.outcome == "not_covered"
    assert result.details["basis"] == "nonconsumer_primary_purpose"
    assert ctx.outcomes_read["AR-01:R1"] == purpose


def test_mla_unknown_purpose_is_not_business_or_nonconsumer():
    ctx = RuleContext(DictSource({}, {}, {}, {}, {("AR-01", "R1"): "indeterminate"}), date(2027, 3, 1))
    assert mla_coverage(ctx, "R1").outcome == "indeterminate"


def test_mla_nonconsumer_override_is_not_substituted_for_raw_purpose():
    class Overridden(DictSource):
        def raw_outcome(self, rule_id, subject_id):
            from los.rules.base import Result

            return Result("indeterminate")

        def outcome(self, rule_id, subject_id):
            from los.rules.base import Result

            return Result("agricultural")

    ctx = RuleContext(Overridden({}, {}, {}, {}, {}), date(2027, 3, 1))
    assert mla_coverage(ctx, "R1").outcome == "indeterminate"


def test_mla_each_primary_consumer_is_stable_and_visible():
    class WithSimulation(DictSource):
        def mla_draft_events(self, app, request, as_of):
            from los.rules.mla_personal_scope import snapshot

            scope = snapshot(RuleContext(self, as_of), request)
            return [
                {
                    "id": 1,
                    "kind": "mla_transaction_attested_draft",
                    "payload": {
                        "purpose": "personal_loan",
                        "financed_object": "",
                        "secured_object": "",
                        "cash_out": False,
                        "written_installment_count": 24,
                        "written_agreement_document_id": "DOC",
                        "consumer_credit": True,
                        "reg_z_disclosures_apply": True,
                        "credit_request_id": request,
                        "scope_snapshot": scope,
                    },
                },
                {
                    "id": 2,
                    "kind": "mla_check_attested_draft",
                    "payload": {"party_id": "P2", "method": "simulation", "result": "covered"},
                },
            ]

    facts = {
        ("credit_request", "R1"): {"credit_form": "closed_end", "term_months": 24, "payment_frequency": "monthly"},
        ("party", "P1"): {"party_kind": "individual"},
        ("party", "P2"): {"party_kind": "individual"},
        ("application_party", "A1"): {"role": "applicant", "liability": "primary"},
        ("application_party", "A2"): {"role": "co_applicant", "liability": "primary"},
    }
    children = {("application", "A", "application_party"): ["A2", "A1"]}
    parents = {
        ("credit_request", "R1", "application"): "A",
        ("application_party", "A1", "party"): "P1",
        ("application_party", "A2", "party"): "P2",
    }
    ctx = RuleContext(WithSimulation(facts, children, parents, {}, {("AR-01", "R1"): "consumer"}), date(2027, 3, 1))
    result = mla_coverage(ctx, "R1")
    assert result.outcome == "indeterminate"
    assert result.details["status"] == "covered_simulation"
    assert [(item["party_id"], item["status"]) for item in result.details["consumers"]] == [
        ("P1", "unknown"),
        ("P2", "covered_simulation"),
    ]
    facts[("party", "P2")]["party_kind"] = "legal_entity"
    result = mla_coverage(RuleContext(ctx._source, ctx.as_of), "R1")
    assert result.outcome == "indeterminate"
    assert result.details["consumers"][1]["status"] == "unknown"
