"""Request-scoped paired flood notice operations."""

import shutil
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.operations import open_session
from los.workflow.events import events_of

APP = "/applications/s06-app-1"
USER = "u-officer"
REQUEST = "s06-cr-1"
PARTY = "s06-party-1"


@pytest.mark.operation("notices.preview", "notices.send")
@pytest.mark.spec("N-06", "N-07", "DL-29")
def test_flood_escrow_preview_and_send_keep_the_credit_request(api, tmp_path):
    root = tmp_path / "flood-seed"
    root.mkdir()
    shutil.copytree(Path(__file__).resolve().parents[2] / "data" / "seed" / "s06-flood-home", root / "s06")
    with open_session(api.db) as rt:
        load_seed(rt.conn, rt.catalog, rt.store, root)
    assert api.post(f"{APP}/determinations/run", {}, USER).status_code == 200
    preview = api.get(f"{APP}/notices/N-07/preview", USER, credit_request_id=REQUEST)
    assert preview.status_code == 200, preview.text
    assert preview.json()["data_snapshot"]["credit_request_id"] == REQUEST
    body = {"recipient_party_id": PARTY, "method": "us_mail", "credit_request_id": REQUEST}
    refused = api.post(f"{APP}/notices/N-06/send", {**body, "method": "oral"}, USER)
    assert refused.status_code == 403
    sent = api.post(f"{APP}/notices/N-06/send", body, USER)
    assert sent.status_code == 200, sent.text
    with open_session(api.db) as rt:
        (n06,) = events_of(rt, "s06-app-1", "notice_sent:N-06")
        (n07,) = events_of(rt, "s06-app-1", "notice_sent:N-07")
        assert n06.payload["credit_request_id"] == n07.payload["credit_request_id"] == REQUEST
        assert n06.payload["communication_ids"] == sent.json()["communication_ids"]
        assert n06.payload["paired_communication_ids"] == n07.payload["communication_ids"]
    retry = api.post(f"{APP}/notices/N-07/send", body, USER)
    assert retry.status_code == 200, retry.text
    assert retry.json()["communication_ids"] == n07.payload["communication_ids"]
