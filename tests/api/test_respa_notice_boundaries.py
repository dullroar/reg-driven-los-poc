"""The RESPA demonstration notices are viewable but cannot record provision."""

import pytest

APP = "s01-app-1"
USER = "u-officer"


@pytest.mark.spec("N-14", "N-15", "N-16", "N-17", "N-18")
@pytest.mark.parametrize("notice", ("N-14", "N-15", "N-16", "N-17", "N-18"))
def test_respa_preview_is_catalogued_and_not_a_send(api, notice):
    deadlines = api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
    path = f"/applications/{APP}/notices/{notice}"
    sample = api.get(f"{path}/preview", USER)
    assert sample.status_code == 200, sample.text
    assert sample.json()["data_snapshot"] == {"mode": "simulation"}
    assert sample.json()["text"].strip().endswith("Summary for the demonstration. This is not the official form.")
    result = api.post(f"{path}/send", {"recipient_party_id": "s01-party-1", "method": "us_mail"}, USER)
    assert result.status_code == 400, result.text
    assert api.get(f"/applications/{APP}/deadlines", USER).json()["legal"] == deadlines
