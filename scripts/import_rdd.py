#!/usr/bin/env python3
"""Run me when: I install or check a verified offline Foundation release."""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from los.suite_data import install_release, verify_release  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--install", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        if args.install:
            bundle = os.environ.get("RDD_BUNDLE", "")
            if not bundle:
                raise ValueError("RDD_BUNDLE is required")
            install_release(
                ROOT,
                Path(bundle),
                os.environ.get("RDD_BUNDLE_REVISION", ""),
                os.environ.get("RDD_BUNDLE_LOCK_SHA256", ""),
            )
        else:
            verify_release(ROOT)
    except (ValueError, OSError) as exc:
        print(f"RDD import: {exc}", file=sys.stderr)
        return 1
    print("RDD release verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
