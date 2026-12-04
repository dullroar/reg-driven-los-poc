"""Helpers that read the specification text for `why.attribute`. These are helpers, not operations.

Specification Part I (the requirement table) and Part II section 3 (the data definitions).
The functions take the text of the file, so a test can give a small text. `load_spec_text` reads the real file once.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

SPEC_FILE = Path(__file__).resolve().parents[3] / "docs" / "spec" / "regulation-driven-loan-origination-requirements.md"
_PART_ONE_END = "## Part II"
_HEADING = re.compile(r"^(#+)\s")
_PART_ONE_COLUMNS = ("id", "capability", "regimes", "required_by")


@lru_cache(maxsize=1)
def load_spec_text() -> str:
    """Read the specification file once for each process."""
    return SPEC_FILE.read_text(encoding="utf-8")


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def requirement_row(spec_text: str, req_id: str) -> dict | None:
    """Return the row of Part I with this ID as `{id, capability, regimes, required_by}`, or `None`."""
    for line in spec_text.split(_PART_ONE_END, 1)[0].splitlines():
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if cells and cells[0] == req_id and len(cells) >= len(_PART_ONE_COLUMNS):
            return dict(zip(_PART_ONE_COLUMNS, cells, strict=False))
    return None


def section_text(spec_text: str, heading_prefix: str) -> str:
    """Return the text of the section whose heading starts with the prefix, with its sub-sections.

    The section ends at the next heading of the same level or a higher level. Return an empty text when absent.
    """
    lines = spec_text.splitlines()
    for start, line in enumerate(lines):
        if not line.startswith(heading_prefix):
            continue
        level = len(_HEADING.match(line).group(1)) if _HEADING.match(line) else 0
        end = len(lines)
        for index in range(start + 1, len(lines)):
            found = _HEADING.match(lines[index])
            if found and len(found.group(1)) <= level:
                end = index
                break
        return "\n".join(lines[start:end]).strip()
    return ""
