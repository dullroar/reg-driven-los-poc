"""AR-01 primary purpose."""

from datetime import date
from decimal import Decimal

import pytest

from los.rules.ar01_primary_purpose import AGRICULTURAL, BUSINESS_COMMERCIAL, CONSUMER, primary_purpose
from los.rules.base import INDETERMINATE, DictSource, RuleContext

pytestmark = pytest.mark.spec("AR-01")

ANALYSIS_VERSION = 100
MISSING_ANALYSIS = ("credit_request:CR1:primary_purpose_analysis",)


class VersionedSource(DictSource):
    """A `DictSource` with numbered fact versions, as in the database: a later record has a higher number."""

    def __init__(self, facts, children, versions):
        super().__init__(facts, children, {}, {}, {})
        self._versions = versions

    def fact(self, entity, entity_id, attribute):
        found = super().fact(entity, entity_id, attribute)
        if found is None:
            return None
        default = ANALYSIS_VERSION if attribute == "primary_purpose_analysis" else 1
        return found[0], str(self._versions.get((entity_id, attribute), default))


def context(*rows, analysis=None, versions=None, uses=None):
    """One credit request CR1. Each row is (purpose class, amount).

    The analysis is newer than each allocation fact, unless `versions` {(row ID, attribute): number} says otherwise.
    """
    facts = {}
    ids = []
    for number, (purpose_class, amount) in enumerate(rows, start=1):
        ids.append(f"PA{number}")
        facts[("purpose_allocation", f"PA{number}")] = {"purpose_class": purpose_class, "amount": Decimal(amount)}
        if uses is not None:
            facts[("purpose_allocation", f"PA{number}")]["use_of_proceeds"] = uses[number - 1]
    if analysis is not None:
        record = dict(analysis)
        if "allocation_versions" not in record:
            record["allocation_versions"] = {
                item: {"amount": "1", "purpose_class": "1", "use_of_proceeds": "1" if uses is not None else None}
                for item in ids
            }
        facts[("credit_request", "CR1")] = {"primary_purpose_analysis": record}
    children = {("credit_request", "CR1", "purpose_allocation"): ids}
    return RuleContext(VersionedSource(facts, children, versions or {}), date(2027, 3, 1))


def analysis(conclusion):
    return {"conclusion": conclusion, "reasons": "Reasons.", "analyst_user_id": "u-1"}


def test_purpose_stale_analysis_stays_indeterminate_when_allocation_becomes_single_class():
    record = {
        **analysis("agricultural"),
        "allocation_versions": {"PA1": {"amount": "1", "purpose_class": "1", "use_of_proceeds": None}},
    }
    result = primary_purpose(
        context(("personal_family_household", "100"), analysis=record, versions={("PA1", "purpose_class"): 101}), "CR1"
    )
    assert result.outcome == INDETERMINATE
    assert result.details["analysis_status"] == "stale"
    assert "purpose_class" in str(result.details)


def test_purpose_snapshot_detects_removed_allocation_even_when_versions_are_older():
    record = {
        **analysis("agricultural"),
        "allocation_versions": {
            "PA1": {"amount": "1", "purpose_class": "1", "use_of_proceeds": None},
            "PA2": {"amount": "1", "purpose_class": "1", "use_of_proceeds": None},
        },
    }
    result = primary_purpose(context(("agricultural", "100"), analysis=record), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.details["analysis_status"] == "stale"


def test_purpose_snapshot_detects_new_optional_use_even_when_version_id_is_older():
    record = {
        **analysis("agricultural"),
        "allocation_versions": {"PA1": {"amount": "1", "purpose_class": "1", "use_of_proceeds": None}},
    }
    result = primary_purpose(context(("agricultural", "100"), analysis=record, uses=("machinery_equipment",)), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.details["analysis_status"] == "stale"


def test_purpose_snapshot_matching_exact_versions_is_current():
    record = {
        **analysis("agricultural"),
        "allocation_versions": {"PA1": {"amount": "1", "purpose_class": "1", "use_of_proceeds": None}},
    }
    result = primary_purpose(context(("agricultural", "100"), analysis=record), "CR1")
    assert result.outcome == AGRICULTURAL
    assert result.details["analysis_status"] == "current"


def test_purpose_legacy_analysis_without_provenance_needs_confirmation():
    record = {**analysis("agricultural"), "allocation_versions": None}
    result = primary_purpose(context(("agricultural", "100"), analysis=record), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.details["allocation_changes"]["provenance_missing"] is True


def test_purpose_added_partial_allocation_stales_before_missing_amount():
    record = {
        **analysis("agricultural"),
        "allocation_versions": {"PA1": {"amount": "1", "purpose_class": "1", "use_of_proceeds": None}},
    }
    ctx = context(("agricultural", "100"), ("agricultural", "5"), analysis=record)
    del ctx._source._facts[("purpose_allocation", "PA2")]["amount"]  # noqa: SLF001
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == INDETERMINATE
    assert result.details["allocation_changes"]["added"] == ["PA2"]
    assert result.missing_facts == MISSING_ANALYSIS


def test_a_single_class():
    result = primary_purpose(context(("agricultural", "100000")), "CR1")
    assert result.outcome == AGRICULTURAL
    assert result.details["method"] == "majority"


def test_personal_family_household_gives_consumer():
    assert primary_purpose(context(("personal_family_household", "5000")), "CR1").outcome == CONSUMER


def test_a_60_40_split_without_a_named_analysis_is_indeterminate():
    result = primary_purpose(context(("agricultural", "60"), ("personal_family_household", "40")), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("credit_request:CR1:primary_purpose_analysis",)
    assert result.details["shares"] == {"agricultural": "0.6", "personal_family_household": "0.4"}


def test_a_documented_majority_decides_a_60_40_split():
    ctx = context(("agricultural", "60"), ("personal_family_household", "40"), analysis=analysis("agricultural"))
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == AGRICULTURAL
    assert result.details["shares"] == {"agricultural": "0.6", "personal_family_household": "0.4"}


def test_an_exact_50_50_split_without_analysis_is_indeterminate():
    result = primary_purpose(context(("agricultural", "50"), ("personal_family_household", "50")), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("credit_request:CR1:primary_purpose_analysis",)


def test_an_exact_50_50_split_with_analysis_follows_the_analysis():
    ctx = context(("agricultural", "50"), ("personal_family_household", "50"), analysis=analysis("consumer"))
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == CONSUMER
    assert result.details["method"] == "documented_analysis"


def test_an_analysis_that_differs_from_the_majority_decides():
    ctx = context(("agricultural", "80"), ("business_commercial", "20"), analysis=analysis("business_commercial"))
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == BUSINESS_COMMERCIAL
    assert result.details["method"] == "documented_analysis"


def test_no_allocation_rows_is_indeterminate():
    assert primary_purpose(context(), "CR1").outcome == INDETERMINATE


def test_an_analysis_without_a_valid_conclusion_does_not_decide():
    ctx = context(("agricultural", "50"), ("business_commercial", "50"), analysis={"conclusion": "other"})
    assert primary_purpose(ctx, "CR1").outcome == INDETERMINATE


@pytest.mark.parametrize("field", ["reasons", "analyst_user_id"])
def test_an_analysis_with_no_reasons_or_analyst_does_not_decide(field):
    record = analysis("consumer")
    record[field] = " "
    ctx = context(("agricultural", "60"), ("personal_family_household", "40"), analysis=record)
    assert primary_purpose(ctx, "CR1").outcome == INDETERMINATE


# -- SYS-D04: an analysis that is older than a purpose allocation fact does not decide ------------------

MIXED = (("agricultural", "30000"), ("personal_family_household", "90000"))
USES = ("machinery_equipment", "family_living")


@pytest.mark.spec("AT-20")
@pytest.mark.parametrize("attribute", ["amount", "purpose_class", "use_of_proceeds"])
def test_an_analysis_older_than_an_allocation_change_does_not_decide(attribute):
    changed = {("PA2", attribute): ANALYSIS_VERSION + 1}
    ctx = context(*MIXED, analysis=analysis("agricultural"), uses=USES, versions=changed)
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == MISSING_ANALYSIS
    assert "older" in result.rationale
    # The determination keeps the versions that it compared, so F-4 runs the rule again.
    assert ctx.facts_read[f"purpose_allocation:PA2:{attribute}"] == str(ANALYSIS_VERSION + 1)
    assert "credit_request:CR1:primary_purpose_analysis" in ctx.facts_read


def test_a_new_analysis_after_the_change_decides_again():
    versions = {("PA2", "amount"): ANALYSIS_VERSION + 1, ("CR1", "primary_purpose_analysis"): ANALYSIS_VERSION + 2}
    record = {
        **analysis("personal_family_household"),
        "allocation_versions": {
            "PA1": {"amount": "1", "purpose_class": "1", "use_of_proceeds": "1"},
            "PA2": {"amount": str(ANALYSIS_VERSION + 1), "purpose_class": "1", "use_of_proceeds": "1"},
        },
    }
    ctx = context(*MIXED, analysis=record, uses=USES, versions=versions)
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == CONSUMER
    assert result.details["method"] == "documented_analysis"


@pytest.mark.parametrize("concluded", ["agricultural", "business_commercial"])
def test_a_single_purpose_with_stale_analysis_needs_confirmation(concluded):
    changed = {("PA1", "amount"): ANALYSIS_VERSION + 1}
    ctx = context(("agricultural", "100"), analysis=analysis(concluded), versions=changed)
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == INDETERMINATE
    assert result.details["analysis_status"] == "stale"


def test_a_single_consumer_purpose_waits_after_an_old_analysis():
    changed = {("PA1", "purpose_class"): ANALYSIS_VERSION + 1}
    ctx = context(("personal_family_household", "100"), analysis=analysis("agricultural"), versions=changed)
    assert primary_purpose(ctx, "CR1").outcome == INDETERMINATE


def test_an_old_consumer_analysis_is_not_dropped_for_a_single_exempt_purpose():
    changed = {("PA1", "amount"): ANALYSIS_VERSION + 1}
    ctx = context(("agricultural", "100"), analysis=analysis("consumer"), versions=changed)
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == MISSING_ANALYSIS
