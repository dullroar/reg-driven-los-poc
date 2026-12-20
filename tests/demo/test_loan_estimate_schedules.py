"""The Loan Estimate schedules of the demonstration files are current, and the tool that makes them runs.

`data/demo/generate_loan_estimate_schedules.py` writes the payment schedule into the pricing step of five files.
Two of the files price the loan again after the decision, with no terms. The tool must find the step that sets the rate.
"""

import importlib.util
import json
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[2] / "data" / "demo"
SOURCE = DEMO / "generate_loan_estimate_schedules.py"


@pytest.fixture(scope="module")
def generator():
    specification = importlib.util.spec_from_file_location("loan_estimate_schedules", SOURCE)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def text(path: Path) -> str:
    """The text of a file with the line ends of the repository, on each machine."""
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def test_the_tool_has_the_five_files_and_each_is_in_the_portfolio(generator):
    assert len(generator.CASES) == 5
    assert "20-sample-loan.json" in generator.CASES
    for name in generator.CASES:
        assert (generator.PORTFOLIO / name).is_file()


def test_the_schedule_of_each_file_is_current(generator):
    for name in generator.CASES:
        path = generator.PORTFOLIO / name
        assert generator.refresh(path).replace("\r\n", "\n") == text(path), name


def test_a_file_with_a_second_pricing_step_keeps_that_step(generator):
    # Files 07 and 08 price the loan again after the decision. That step has no terms and gets no schedule.
    for name in ("07-closing.json", "08-booked-home.json"):
        steps = json.loads(generator.refresh(generator.PORTFOLIO / name))
        pricing = [step["body"]["terms"] for step in steps if step["op"] == "applications.price"]
        assert len(pricing) == 2
        assert [bool(terms) for terms in pricing] == [True, False]


def test_the_check_passes_and_a_run_changes_no_file(generator, tmp_path, monkeypatch):
    for name in generator.CASES:
        (tmp_path / name).write_bytes(text(generator.PORTFOLIO / name).encode("utf-8"))
    monkeypatch.setattr(generator, "PORTFOLIO", tmp_path)
    generator.main(["--check"])
    generator.main([])
    for name in generator.CASES:
        assert (tmp_path / name).read_bytes() == text(DEMO / "portfolio" / name).encode("utf-8"), name


def test_the_check_stops_for_a_stale_schedule(generator, tmp_path, monkeypatch):
    for name in generator.CASES:
        (tmp_path / name).write_bytes(text(generator.PORTFOLIO / name).encode("utf-8"))
    stale = tmp_path / "20-sample-loan.json"
    old = rb"\"prepaid_interest\":\"1188.25\""
    assert stale.read_bytes().count(old) == 1
    stale.write_bytes(stale.read_bytes().replace(old, old.replace(b"1188.25", b"1188.26")))
    monkeypatch.setattr(generator, "PORTFOLIO", tmp_path)
    with pytest.raises(SystemExit, match="20-sample-loan.json: stale"):
        generator.main(["--check"])
