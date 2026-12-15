"""Check the authorized native directory without calling the independent reviewer."""

import pytest

from los.review.contract import DOMAINS


@pytest.mark.operation("regimes.status", "compliance_file.get")
def test_directory_is_additive_and_offline(api):
    base = "/applications/s01-app-1"
    report = api.get(base + "/regimes", "u-exam")
    file = api.get(base + "/compliance-file", "u-exam")
    assert report.status_code == file.status_code == 200
    status, proof = report.json(), file.json()
    assert len(status["regimes"]) == 15
    suite = status["suite_directory"]
    assert suite == proof["suite_directory"]
    assert suite["status"] == "available"
    assert [row["key"] for row in suite["domains"]] == list(DOMAINS)
    assert suite["auditor"]["key"] == "auditor"
    assert suite["auditor"]["state"] == "review_only"
    assert all(row["authority_url"].startswith("https://") and row["name"] for row in suite["domains"])
    assert api.get(base + "/regimes", "u-appraiser").status_code == 403
    assert api.get(base + "/compliance-file", "u-appraiser").status_code == 403
