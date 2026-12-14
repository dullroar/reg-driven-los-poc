"""D14 action-date originator evidence is independent of locked register bytes."""

import hashlib
import json
from datetime import date

import pytest

from los.clock import FixedClock
from los.db.connection import connect
from los.reports.hmda_originator import GAP, originator_cell
from los.runtime import runtime_for
from tests.api.conftest import NOW, REFERENCE_DIR
from tests.api.test_b03_originator_recording import COMPLIANCE, EXAMINER
from tests.api.test_rdd_originator import CORRECTIONS, setup_register, stored
from tests.reports.test_reports import CR


@pytest.mark.parametrize("locked", [False, True])
def test_action_date_review_distinguishes_open_and_locked_register(api, catalog, locked):
    body = setup_register(api, catalog, locked=locked)
    before = stored(api)
    before_row = json.loads(before[0])
    assert before_row["fig_values"]["95"] == ["123456", ""]
    assert api.post(CORRECTIONS, body, EXAMINER).status_code == 403
    answer = api.post(CORRECTIONS, body, COMPLIANCE)
    assert answer.status_code == 200, answer.text
    assert answer.json()["disposition"] == ("pending_locked" if locked else "applied")
    assert api.post(CORRECTIONS, body, COMPLIANCE).json() == answer.json()
    after = stored(api)
    correction = api.get(CORRECTIONS, COMPLIANCE).json()["items"][0]
    assert correction["original_row_sha256"] == hashlib.sha256(before[0].encode()).hexdigest()
    assert correction["original_lineage_sha256"] == hashlib.sha256(before[1].encode()).hexdigest()
    conn = connect(api.db)
    try:
        rt = runtime_for(conn, catalog, FixedClock(NOW), REFERENCE_DIR)
        selected = originator_cell(rt, CR, date(2027, 2, 15))
        wrong_date = originator_cell(rt, CR, date(2026, 1, 1))
    finally:
        conn.close()
    assert wrong_date == ["", GAP]
    if locked:
        assert after == before
        assert selected == ["", GAP]
        assert correction["current_row_sha256"] == correction["original_row_sha256"]
    else:
        assert selected == ["234567", ""]
        assert json.loads(after[0])["fig_values"]["95"] == ["234567", ""]
        assert after != before


def test_pinned_reviewer_rejects_originator_register_object():
    """The released wire prohibits a LAR even when its item is valid synthetic data."""
    import os
    import subprocess
    from pathlib import Path

    root = os.environ.get("RDD_D14_REVIEWER")
    python = os.environ.get("RDD_D14_REVIEWER_PYTHON")
    revision = os.environ.get("RDD_D14_REVIEWER_REVISION")
    if not all((root, python, revision)):
        pytest.skip("set the clean pinned reviewer to verify the release privacy guard")
    root = Path(root)
    assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == revision
    assert not subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True).strip()
    assert (root / "suite.lock.json").read_bytes() == (
        Path(__file__).resolve().parents[2] / "suite.lock.json"
    ).read_bytes()
    child = """from compliance_common import review_wire as w
schema=w._wire_contract("1.1")["hmda"].schema
try:
 w._case_privacy({"lar":{"nmls_identifier":"123456"}}, schema)
except w.ContractError:
 print("restricted")
else:
 raise SystemExit("LAR unexpectedly accepted")
"""
    result = subprocess.run([python, "-c", child], cwd=root, text=True, capture_output=True, check=True, timeout=30)
    assert result.stdout.strip() == "restricted"
