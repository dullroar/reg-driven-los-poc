"""Proves that the package installs and the command starts. Later tests replace nothing here."""

import los
from los.cli import main


def test_package_has_a_version():
    assert los.__version__


def test_cli_prints_help_and_returns_zero(capsys):
    assert main([]) == 0
    assert "loan origination" in capsys.readouterr().out
