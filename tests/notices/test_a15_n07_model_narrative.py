"""Scratch tests for the N-07 escrow model wording; no filing or legal approval."""

import pytest

from los.notices.render import render


@pytest.mark.spec("N-07")
@pytest.mark.parametrize("branch", ["required", "conditional"])
@pytest.mark.parametrize("wording", ["same frequency", "duration of your loan", "insurance provider"])
def test_narrative_n07_escrow_describes_cadence_duration_and_payment_recipient(branch, wording):
    data = {
        "creditor_name": "Example Lender",
        "property": "100 Example Road",
        "required_properties": ["Home"] if branch == "required" else [],
        "conditional_properties": ["Home"] if branch == "conditional" else [],
    }
    notice = " ".join(render("N-07", data).text.lower().split())
    assert "escrow account" in notice
    assert wording in notice
    if branch == "required":
        assert "federal law requires" in notice
    else:
        assert "federal law may require" in notice
        assert "if we notify you" in notice
        assert "federal law requires us to escrow" not in notice
