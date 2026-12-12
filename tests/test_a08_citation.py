"""Joint intent points to the verified Regulation B provision."""

from los.operations.citations import resolve_citation


def test_joint_intent_citation_uses_verified_subsection():
    parts = resolve_citation("12 CFR 1002.7(d)(1)")
    assert [part["url"] for part in parts if part["url"]] == [
        "https://www.consumerfinance.gov/rules-policy/regulations/1002/7/#d-1"
    ]
