"""Keep the local full level in sync with the two required hosted workflows."""

import re
import textwrap
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST_WORKFLOW = ".github/workflows/test.yml"
CONTEXT_WORKFLOW = ".github/workflows/context.yml"
RUN = re.compile(r"^(?: {6}- | {8})run:[ \t]+([^\n]+)((?:\n {10,}[^\n]*)*)", re.MULTILINE)

# The declaration adds report output to the hosted test command. The controls
# shim uses the same pin and ci profile as the hosted command.
HOSTED_COMMAND = {
    "LOS_TEST_JUNIT_DIR=.pytest_cache/test-levels python3 scripts/dev.py check": "python3 scripts/dev.py check",
    "python3 scripts/check_context.py": (
        "python3 -m deterministic_controls check --root . --profile ci --format json "
        '--report "$RUNNER_TEMP/controls.json"'
    ),
}


def workflow_commands(workflow):
    commands = set()
    for run, body in RUN.findall(workflow):
        command = textwrap.dedent(body.lstrip("\n")).strip() if run.strip() == "|" else run.strip()
        commands.add(command)
    return commands


def command_diff(full, hosted):
    declared = {HOSTED_COMMAND.get(command, command) for command in full["commands"]}
    declared.update(full["ci_only"])
    return sorted(hosted - declared), sorted(declared - hosted)


def test_full_level_matches_required_workflows():
    full = tomllib.loads((ROOT / "test-levels.toml").read_text(encoding="utf-8"))["levels"]["full"]
    assert full["ci_workflow"] == TEST_WORKFLOW
    assert full["ids"] == "junit:.pytest_cache/test-levels/*.xml"

    hosted = workflow_commands((ROOT / TEST_WORKFLOW).read_text(encoding="utf-8"))
    hosted |= workflow_commands((ROOT / CONTEXT_WORKFLOW).read_text(encoding="utf-8"))
    assert command_diff(full, hosted) == ([], [])


def test_command_diff_detects_workflow_and_declaration_drift():
    full = {"commands": ["python3 scripts/dev.py check", "python3 scripts/check_catalog.py"], "ci_only": []}
    workflow = """
      - name: Lint and tests
        run: python3 scripts/dev.py check
      - run: python3 scripts/check_parameters.py
"""
    missing, extra = command_diff(full, workflow_commands(workflow))
    assert missing == ["python3 scripts/check_parameters.py"]
    assert extra == ["python3 scripts/check_catalog.py"]
