"""Tests of the command frame: discovery of the modules in `los.commands`."""

import pytest

from los import commands
from los.cli import main

COMMAND_MODULE = """
def register(subparsers):
    parser = subparsers.add_parser("hello-test", help="test command")
    parser.add_argument("--name", default="world")
    parser.set_defaults(handler=run)


def run(args):
    print("hello " + args.name)
    return 3
"""


@pytest.fixture
def extra_command(tmp_path, monkeypatch):
    (tmp_path / "zz_hello_test.py").write_text(COMMAND_MODULE)
    monkeypatch.setattr(commands, "__path__", [*commands.__path__, str(tmp_path)])


def test_no_command_prints_help_and_returns_zero(capsys):
    assert main([]) == 0
    assert "usage: los" in capsys.readouterr().out


def test_version(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.startswith("los ")


def test_a_command_module_is_found_and_run(extra_command, capsys):
    assert main(["hello-test", "--name", "x"]) == 3
    assert capsys.readouterr().out.strip() == "hello x"


def test_help_lists_a_found_command(extra_command, capsys):
    assert main([]) == 0
    assert "hello-test" in capsys.readouterr().out
