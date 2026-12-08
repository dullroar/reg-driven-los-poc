"""Repairs of the new-eyes audit that an operation gives, with no screen (step r02-screen-text)."""

import pytest


@pytest.mark.operation("names.resolve")
def test_a_variant_of_a_deadline_has_its_own_name(api, user_with):
    refs = "spec:DL-08,spec:DL-08 regime b"
    found = api.get("/names", user_with("loan_officer"), refs=refs)
    assert found.status_code == 200, found.text
    names = [item["text"] for item in found.json()["items"]]
    assert "regime B" in names[1]
    assert names[0] != names[1]
