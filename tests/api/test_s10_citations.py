"""A client can resolve authority links without using a screen."""

import pytest


@pytest.mark.operation("citations.resolve")
def test_resolve_citation_returns_exact_text_and_official_target(api, user_with):
    for user in ("u-officer", user_with("examiner")):
        response = api.get("/citations/resolve", user, citation="§ 1002.9(c)(1)")
        assert response.status_code == 200, response.text
        assert response.json()["parts"] == [
            {"text": "§ 1002.9(c)(1)", "url": "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"}
        ]
