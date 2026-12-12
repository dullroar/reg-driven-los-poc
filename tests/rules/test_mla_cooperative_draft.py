from copy import deepcopy
from datetime import date

import pytest

from los.rules.ar21_mla_coverage import mla_coverage
from los.rules.base import DictSource, RuleContext
from los.rules.respa_property import current_scope


class DocumentarySource(DictSource):
    def documented_request_fact(self, request, attribute, version, value):
        return request == "R" and attribute == "respa_property_basis" and value.get("document_id") == "DOC"


def decide(*, documented=True, stale=False, outside=False, lien=1, individual=True):
    record = {
        "request_id": "R",
        "application_id": "A",
        "as_of_date": "2027-03-01",
        "source": "Fictional unit ownership document",
        "document_id": "DOC" if documented else None,
        "liens": [
            {
                "collateral_link_id": "L2" if outside else "L",
                "collateral_id": "P",
                "mode": "present",
                "structure_type": "individual_cooperative",
                "individual_occupancy_interest": individual,
            }
        ],
        "all_security_documented": not outside,
    }
    facts = {
        ("credit_request", "R"): {"respa_property_basis": record},
        ("collateral", "P"): {
            "collateral_type": "other",
            "cooperative_unit": True,
            "attached_to_real_property": "N",
            "has_structure": "Y",
        },
        ("collateral_link", "L"): {"lien_position": lien},
    }
    children = {("credit_request", "R", "collateral_link"): ["L"]}
    parents = {("collateral_link", "L", "collateral"): "P", ("credit_request", "R", "application"): "A"}
    source = DocumentarySource(facts, children, parents, {}, {("AR-01", "R"): "consumer"})
    record["scope_snapshot"] = deepcopy(current_scope(RuleContext(source, date(2027, 3, 1)), "R"))
    if stale:
        facts["collateral_link", "L"]["lien_position"] = 2
    return mla_coverage(RuleContext(source, date(2027, 3, 1)), "R")


def test_mla_cooperative_documented_individual_interest_without_real_property_attachment():
    result = decide()
    assert result.outcome == "not_covered"
    assert result.details["basis"] == "cooperative_dwelling_lien"


@pytest.mark.parametrize(
    "options", [dict(documented=False), dict(stale=True), dict(outside=True), dict(lien=None), dict(individual=False)]
)
def test_mla_cooperative_unproved_scope_remains_review(options):
    assert decide(**options).outcome == "indeterminate"
