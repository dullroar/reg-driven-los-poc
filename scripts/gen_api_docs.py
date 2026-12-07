#!/usr/bin/env python3
"""Write the two copies of the API description: `docs/openapi.json` and the table of operations in `docs/api.md`.

Run me when: I added or changed an operation, its path, its roles, its body fields or its summary.

Usage (in the project environment, because it imports the product):
  python3 scripts/dev.py run -- python scripts/gen_api_docs.py [--check] [--root DIR]

The document comes from the operation registry (`src/los/api/openapi.py`). The table is the output of
`scripts/check_api_parity.py table`, between two marker comments. With `--check` it writes nothing and fails when
a file is stale.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = "docs/api.md"
DOCUMENT = "docs/openapi.json"
BEGIN = "<!-- operations:begin (scripts/gen_api_docs.py) -->"
END = "<!-- operations:end -->"


def _parity():
    spec = importlib.util.spec_from_file_location("check_api_parity", ROOT / "scripts" / "check_api_parity.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass in the script needs its module in `sys.modules`
    spec.loader.exec_module(module)
    return module


def document_text() -> str:
    from los.api.openapi import build_document

    return json.dumps(build_document(ROOT / "data" / "reference"), indent=2, sort_keys=True) + "\n"


def page_text(page: str) -> str | None:
    """The page with a new table between the markers, or `None` when a marker is missing."""
    before, begin, rest = page.partition(BEGIN)
    _old, end, after = rest.partition(END)
    if not begin or not end:
        return None
    parity = _parity()
    table = "\n".join(parity.table(parity.read_registry(ROOT, [])))
    return f"{before}{BEGIN}\n{table}\n{END}{after}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="write nothing; fail when a file is stale")
    parser.add_argument("--root", type=Path, default=ROOT, help="the folder that holds `docs/`")
    args = parser.parse_args(argv)
    page_path = args.root / PAGE
    page = page_path.read_text(encoding="utf-8")
    new_page = page_text(page)
    if new_page is None:
        print(f"gen_api_docs: {PAGE} lacks a marker line: {BEGIN} or {END}")
        return 1
    document_path = args.root / DOCUMENT
    old_document = document_path.read_text(encoding="utf-8") if document_path.is_file() else ""
    files = [(DOCUMENT, document_path, old_document, document_text()), (PAGE, page_path, page, new_page)]
    stale = [(name, path, new) for name, path, old, new in files if old != new]
    for name, path, new in stale:
        if args.check:
            print(f"gen_api_docs: {name} is stale; run `python3 scripts/dev.py run -- python scripts/gen_api_docs.py`")
        else:
            path.write_text(new, encoding="utf-8")
            print(f"gen_api_docs: wrote {name}")
    if not stale:
        print("gen_api_docs: the files are current")
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
