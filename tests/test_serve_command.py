"""The command `los serve`: the seed for the IDs of the records that the server makes."""

import argparse

import pytest
import uvicorn

from los.commands import serve
from los.types import fixed_ids, new_id


@pytest.fixture
def started(monkeypatch):
    """Put a function in the place of the server. It makes three IDs and gives them back."""
    made = []

    def fake_run(app, **options):
        made.extend(new_id() for _ in range(3))

    monkeypatch.setattr(uvicorn, "run", fake_run)
    monkeypatch.setattr("los.web.app.create_app", lambda db: object())
    return made


def run() -> int:
    return serve.run(argparse.Namespace(db=None, host="127.0.0.1", port=8000))


def test_a_seed_gives_the_server_a_fixed_sequence_of_ids(started, monkeypatch, capsys):
    monkeypatch.setenv(serve.ID_SEED_VARIABLE, "walk-sample")
    assert run() == 0
    with fixed_ids("walk-sample"):
        assert started == [new_id() for _ in range(3)]
    assert "LOS_ID_SEED is set" in capsys.readouterr().out
    assert new_id() not in started


@pytest.mark.parametrize("value", [None, "", "  "])
def test_with_no_seed_the_ids_are_random(started, monkeypatch, capsys, value):
    if value is None:
        monkeypatch.delenv(serve.ID_SEED_VARIABLE, raising=False)
    else:
        monkeypatch.setenv(serve.ID_SEED_VARIABLE, value)
    assert run() == 0
    first = list(started)
    assert run() == 0
    assert len(set(started)) == 6 and first == started[:3]
    assert "LOS_ID_SEED" not in capsys.readouterr().out
