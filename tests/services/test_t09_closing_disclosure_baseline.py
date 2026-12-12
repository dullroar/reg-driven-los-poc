"""Select the delivered LE for the same request, with its exact amounts."""

import hashlib
import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from los.errors import FactError
from los.notices.closing_baseline import select_closing_disclosure_baseline

NOW = datetime(2027, 3, 10, tzinfo=UTC)


def disclosure(identifier, request, amount, sent="2027-03-09T00:00:00+00:00"):
    text = f"notice {identifier}"
    return dict(
        communication_id=identifier,
        sent_at=sent,
        method="in_person",
        content=text,
        content_sha256=hashlib.sha256(text.encode()).hexdigest(),
        data_snapshot=json.dumps(
            {
                "credit_request_id": request,
                "cash_to_close": {"closing_costs": amount},
                "cash_to_close_display": {"closing_costs": "100"},
            }
        ),
    )


def event(row):
    sent = datetime.fromisoformat(row["sent_at"])
    return SimpleNamespace(
        occurred_at=sent,
        recorded_at=sent,
        payload={"communication_ids": [row["communication_id"]], "notice_id": "N-08-LE", "method": row["method"]},
    )


def test_closing_disclosure_baseline_selects_latest_request_and_exact_value():
    a = disclosure("a", "one", "100.49")
    b = disclosure("b", "two", "999")
    c = disclosure("c", "one", "100.50", "2027-03-10T00:00:00+00:00")
    row, data = select_closing_disclosure_baseline([a, b, c], [event(a), event(b), event(c)], "one", NOW)
    assert row["communication_id"] == "c"
    assert data["cash_to_close"]["closing_costs"] == "100.50"


def test_closing_disclosure_baseline_rejects_unscoped_or_unverified_history():
    a = disclosure("a", "one", "100.49")
    unscoped = disclosure("u", None, "20")
    with pytest.raises(FactError, match="scope"):
        select_closing_disclosure_baseline([a, unscoped], [event(a), event(unscoped)], "one", NOW)
    a["content"] = "altered"
    with pytest.raises(FactError, match="evidence"):
        select_closing_disclosure_baseline([a], [event(a)], "one", NOW)
    a = disclosure("a", "one", "100.49")
    with pytest.raises(FactError, match="evidence"):
        select_closing_disclosure_baseline([a], [], "one", NOW)


def test_closing_disclosure_baseline_refuses_ambiguous_same_time_deliveries():
    first = disclosure("a", "one", "100")
    second = disclosure("b", "one", "200")
    with pytest.raises(FactError, match="order"):
        select_closing_disclosure_baseline([first, second], [event(first), event(second)], "one", NOW)


@pytest.mark.spec("N-08")
def test_closing_disclosure_baseline_requires_verification_by_the_as_of_time():
    row = disclosure("a", "one", "100.49")
    sent = event(row)
    sent.recorded_at = datetime(2027, 3, 11, tzinfo=UTC)
    with pytest.raises(FactError, match="evidence"):
        select_closing_disclosure_baseline([row], [sent], "one", NOW)
    sent.recorded_at = sent.occurred_at
    sent.payload["method"] = "us_mail"
    with pytest.raises(FactError, match="evidence"):
        select_closing_disclosure_baseline([row], [sent], "one", NOW)
