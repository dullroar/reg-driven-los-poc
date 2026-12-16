#!/usr/bin/env python3
"""Run me when: I check or restore LOS reference inputs from the pinned release."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from los.suite_data import project_reference  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        count = project_reference(ROOT, write=args.write)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"RDD projection: {exc}", file=sys.stderr)
        return 1
    print(f"RDD projection: {count} exported files; 2 digest-bound historical inputs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
