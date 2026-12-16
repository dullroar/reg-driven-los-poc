"""Check one accessible directory and authorized projections in the existing review screen."""

from html.parser import HTMLParser

from los.review.contract import DOMAINS, _wire
from tests.web import test_independent_review as existing
from tests.web.conftest import sign_in

review_case = existing.review_case


class _Directory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.key = None
        self.links = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "li":
            self.key = attributes.get("data-domain")
        if tag == "a" and self.key:
            assert self.key not in self.links
            self.links[self.key] = attributes["href"]

    def handle_endtag(self, tag):
        if tag == "li":
            self.key = None


def test_review_displays_one_released_directory_for_each_role(review_case, user_with, monkeypatch):
    import los.operations.compliance_review as operation

    client, application, request_id, _ = review_case
    url = f"/applications/{application}/credit-requests/{request_id}/compliance-review"
    _, documents, _ = _wire()
    released = documents["contracts/directory.json"]
    expected = {domain["key"]: domain["authority_url"] for domain in released["domains"]}

    def mixed(rt, app, request, role):
        found = existing._review(rt, app, request, role)
        found["review"].update(as_of="2027-03-01T09:00:00-06:00", auditor={"state": "not_run"})
        return found

    monkeypatch.setattr(operation, "review", mixed)
    for role, present, absent in (
        ("loan_officer", "Review &lt;record&gt;.", "ref-evidence"),
        ("examiner", "ref-evidence", "HIDDEN-ACTION"),
    ):
        sign_in(client, user_with(role, without="examiner" if role == "loan_officer" else "loan_officer"))
        response = client.get(url)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert 'aria-label="Domain review states"' in response.text
        assert present in response.text and absent not in response.text
        assert released["auditor"]["policy_url"] in response.text
        parser = _Directory()
        parser.feed(response.text)
        assert list(parser.links) == list(DOMAINS)
        assert parser.links == expected


def test_offline_review_keeps_local_directory_in_native_disclosure(review_case, monkeypatch):
    import los.operations.compliance_review as operation

    client, application, request_id, _ = review_case
    monkeypatch.setattr(operation, "review", lambda *_args: {"availability": "unavailable"})
    response = client.get(f"/applications/{application}/credit-requests/{request_id}/compliance-review")
    assert response.status_code == 200
    assert "independent review is unavailable" in response.text
    assert '<details aria-label="Domain review states" id="domain-review-states">' in response.text
    assert "<summary>Domain review states</summary>" in response.text
    assert "Independent review: Not available." in response.text
    assert "Local:" in response.text
    parser = _Directory()
    parser.feed(response.text)
    assert list(parser.links) == list(DOMAINS)
