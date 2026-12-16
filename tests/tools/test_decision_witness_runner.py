"""The decision replay accepts only its known result forms."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from verify_rdd_decisions import WITNESSES, _result_digest, _validate_output  # noqa: E402


def test_runner_declares_unique_partial_decisions_and_explicit_holds():
    decisions = [row[0] for row in WITNESSES]
    assert len(decisions) == len(set(decisions)) == 25
    assert all(row[3] for row in WITNESSES)
    assert {
        "D01",
        "D02",
        "D03",
        "D04",
        "D05",
        "D06",
        "D07",
        "D08",
        "D09",
        "D10",
        "D11",
        "D12",
        "D13",
        "D14",
        "D15",
        "D16",
        "D17",
        "D18",
        "D19",
        "D20",
        "D21",
        "D22",
        "D23",
        "D24",
        "D25",
    } == set(decisions)


def test_runner_checks_output_form_and_rejects_invalid_result():
    _validate_output("json_object", '{"scope":"partial"}')
    _validate_output("json_array", '[{"scope":"partial"}]')
    _validate_output("d07", "complete evaluated\nreview evaluated\nmissing not_run\n")
    with pytest.raises(ValueError):
        _validate_output("json_object", "[]")
    with pytest.raises(ValueError):
        _validate_output("d07", "complete evaluated\n")
    _validate_output("pytest", "3 passed in 1.00s")
    with pytest.raises(ValueError):
        _validate_output("pytest", "2 passed, 1 skipped in 1.00s")


def test_pytest_digest_excludes_elapsed_time():
    assert _result_digest("pytest", "3 passed in 1.25s\n") == _result_digest("pytest", "3 passed in 3.50s\n")


def test_d07_rejects_blank_output_line():
    with pytest.raises(ValueError):
        _validate_output("d07", "complete ok\n\nmissing ok")


def test_runner_records_timeout(monkeypatch):
    import subprocess

    import verify_rdd_decisions as decisions

    def timed_out(script, timeout):
        raise subprocess.TimeoutExpired(script, timeout)

    monkeypatch.setattr(decisions, "_run_witness", timed_out)
    result = decisions.run_witnesses(only=["D02"])
    assert result[0]["state"] == "failed"
    assert result[0]["reason"] == "witness_timeout"
