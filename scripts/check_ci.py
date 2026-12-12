#!/usr/bin/env python3
"""Check the exact runnable test workflow graph and its controls.

Run me when: I changed `.github/workflows/test.yml`.

This standard-library checker accepts the reviewed workflow shape only. It checks
job boundaries, steps, conditions, permissions, events and artifact routing. An
intentional workflow change must update this contract and its mutation tests.
The layout may use two or four groups for the hosted comparison.
"""

# ruff: noqa: E501 -- the embedded workflow contract must retain YAML lines.

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ".github/workflows/test.yml"

# Ordered lines preserve YAML nesting and reject unknown properties, conditions,
# alternate commands, and extra jobs. Comments and empty lines do not execute.
EXPECTED = r"""name: test
on:
  pull_request:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  prepare:
    runs-on: ubuntu-latest
    outputs:
      matrix: ${{ steps.layout.outputs.matrix }}
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          version: "0.11.7"
      - run: python3 scripts/dev.py sync
      - id: layout
        run: |
          groups=4
          echo "groups=$groups" >> "$GITHUB_OUTPUT"
          export GROUPS_COUNT=$groups
          python3 -c 'import json, os; print("matrix=" + json.dumps(list(range(int(os.environ["GROUPS_COUNT"]))), separators=(",", ":")))' >> "$GITHUB_OUTPUT"
      - name: Prepare the full inventory
        run: python3 scripts/ci_test_shards.py prepare --groups "${{ steps.layout.outputs.groups }}" --dir "$RUNNER_TEMP/ci-evidence" --sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID" --attempt "$GITHUB_RUN_ATTEMPT"
      - name: Run the catalog
        run: python3 scripts/ci_test_shards.py run --group catalog --dir "$RUNNER_TEMP/ci-evidence" --sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID" --attempt "$GITHUB_RUN_ATTEMPT"
      - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2
        with:
          name: inventory-${{ github.run_id }}-${{ github.run_attempt }}
          path: |
            ${{ runner.temp }}/ci-evidence/manifest.json
            ${{ runner.temp }}/ci-evidence/catalog.json
          if-no-files-found: error
  controls:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          version: "0.11.7"
      - run: python3 scripts/dev.py sync
      - run: python3 scripts/dev.py lint
      - run: python3 scripts/spec_sync.py check
      - run: python3 scripts/check_catalog.py
      - run: python3 scripts/check_parameters.py
      - run: python3 scripts/check_rule_reads.py
      - run: python3 scripts/check_issues.py
      - run: python3 scripts/trace.py coverage --strict
      - run: python3 scripts/trace.py reqs --strict
      - run: python3 scripts/check_api_parity.py
      - run: python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check
      - run: python3 scripts/gen_data_dictionary.py --check
      - run: python3 scripts/dev.py run -- python tools/capture_screens.py --check
      - run: python3 scripts/dev.py los init-db --db var/ci.sqlite3
      - run: python3 scripts/dev.py los load --db var/ci.sqlite3
  shard:
    needs: prepare
    runs-on: ubuntu-latest
    concurrency:
      group: ci-fault-${{ github.run_id }}-${{ matrix.group }}
      cancel-in-progress: true
    strategy:
      fail-fast: false
      matrix:
        group: ${{ fromJSON(needs.prepare.outputs.matrix) }}
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          version: "0.11.7"
      - run: python3 scripts/dev.py sync
      - uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0
        with:
          name: inventory-${{ github.run_id }}-${{ github.run_attempt }}
          path: ${{ runner.temp }}/ci-evidence
      - name: Record runner capacity
        run: |
          echo "Available CPUs: $(nproc)"
          echo "Runner image: ${ImageOS:-unknown} ${ImageVersion:-unknown}"
          echo "Requested pytest workers: 4"
      - name: Hold group zero for the cancellation probe
        if: ${{ matrix.group == 0 }}
        run: sleep 90
      - name: Run shard
        run: python3 scripts/ci_test_shards.py run --group "${{ matrix.group }}" --workers 4 --dir "$RUNNER_TEMP/ci-evidence" --sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID" --attempt "$GITHUB_RUN_ATTEMPT"
      - uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2
        with:
          name: shard-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.group }}
          path: ${{ runner.temp }}/ci-evidence/shard-${{ matrix.group }}.json
          if-no-files-found: error
  fault-wait:
    needs: prepare
    runs-on: ubuntu-latest
    steps:
      - run: sleep 35
  fault-cancel:
    needs: fault-wait
    runs-on: ubuntu-latest
    concurrency:
      group: ci-fault-${{ github.run_id }}-0
      cancel-in-progress: true
    steps:
      - run: echo "Cancellation probe acquired group zero"
  test:
    name: test
    needs: [prepare, controls, shard]
    if: ${{ always() }}
    runs-on: ubuntu-latest
    steps:
      - name: Require successful jobs
        run: test "${{ needs.prepare.result }}" = success && test "${{ needs.controls.result }}" = success && test "${{ needs.shard.result }}" = success
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
      - uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0
        with:
          name: inventory-${{ github.run_id }}-${{ github.run_attempt }}
          path: ${{ runner.temp }}/ci-evidence
      - uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0
        with:
          pattern: shard-${{ github.run_id }}-${{ github.run_attempt }}-*
          path: ${{ runner.temp }}/ci-evidence
          merge-multiple: true
      - name: Verify the full inventory
        run: python3 scripts/ci_test_shards.py verify --dir "$RUNNER_TEMP/ci-evidence" --sha "$GITHUB_SHA" --run-id "$GITHUB_RUN_ID" --attempt "$GITHUB_RUN_ATTEMPT"
"""


def normalized(text: str) -> list[str]:
    return [line.rstrip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def check(root: Path) -> list[str]:
    path = root / WORKFLOW
    if not path.is_file():
        return [f"{WORKFLOW}: the file is missing"]
    lines = normalized(path.read_text(encoding="utf-8"))
    # Only this setting may differ for the two-shard experiment. It generates
    # both the matrix and the manifest size, so those cannot drift apart.
    lines = [line.replace("groups=2", "groups=4") if line.strip() == "groups=2" else line for line in lines]
    expected = normalized(EXPECTED)
    for index, (actual, wanted) in enumerate(zip(lines, expected, strict=False), start=1):
        if actual != wanted:
            return [f"{WORKFLOW}: significant line {index} differs from the reviewed job graph"]
    if len(lines) < len(expected):
        return [f"{WORKFLOW}: missing significant lines starting at {len(lines) + 1}"]
    if len(lines) > len(expected):
        return [f"{WORKFLOW}: extra significant lines starting at {len(expected) + 1}"]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    problems = check(args.root.resolve())
    for line in problems:
        print(line)
    print(f"check_ci: {len(problems)} problem(s)")
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
