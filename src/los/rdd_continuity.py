"""Validate and select local offline demonstration continuity decisions.

This catalog does not establish legal authority or admit a setting to a reader.
The caller must verify the pinned release and its consumer boundary separately.
"""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

_FIELDS = {
    "key",
    "row_id",
    "effective_start",
    "effective_end",
    "value",
    "authority_class",
    "citation",
    "source_url",
    "verified_snapshot_date",
    "extrapolation_method",
    "counsel_review_required_before_production",
    "rationale",
}
_CLASSES = {
    "regulatory_continuity",
    "federal_published_2027",
    "federal_published_2026_grace",
    "cpi_extrapolation",
    "extrapolated_benchmark",
    "institutional_policy",
    "regulatory_alignment_policy",
    "audit_standard",
    "synthetic_demo_profile",
}


def _date(value: object) -> date:
    if not isinstance(value, str):
        raise ValueError("invalid continuity date")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("invalid continuity date")
    return parsed


class _Catalog:
    def __init__(self, rows: tuple[dict, ...], index: dict[str, list[tuple[date, date | None, dict]]]):
        self.rows = rows
        self.index = index


_CACHE: dict[str, _Catalog] = {}


def _load_continuity_catalog(path: Path, *, expected_digest: str | None = None) -> _Catalog:
    def unique(pairs: list[tuple[str, object]]) -> dict:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate continuity field")
            result[key] = value
        return result

    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise ValueError("continuity digest mismatch")
    cached = _CACHE.get(digest)
    if cached is not None:
        return cached
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, list):
        raise ValueError("invalid continuity catalog")
    identifiers = set()
    index: dict[str, list[tuple[date, date | None, dict]]] = {}
    for row in data:
        if not isinstance(row, dict) or set(row) != _FIELDS:
            raise ValueError("invalid continuity fields")
        if any(
            not isinstance(row[k], str) or not row[k].strip()
            for k in _FIELDS - {"value", "counsel_review_required_before_production"}
        ):
            raise ValueError("invalid continuity metadata")
        if (
            row["counsel_review_required_before_production"] is not True
            or row["value"] is None
            or row["authority_class"] not in _CLASSES
        ):
            raise ValueError("invalid continuity decision")
        url = urlparse(row["source_url"])
        host = url.hostname or ""
        if url.scheme != "https" or not (host.endswith(".gov") or host in {"us.aicpa.org", "pcaobus.org"}):
            raise ValueError("invalid continuity source")
        _date(row["verified_snapshot_date"])
        start = _date(row["effective_start"])
        end = None if row["effective_end"] == "ongoing" else _date(row["effective_end"])
        if end is not None and end <= start:
            raise ValueError("invalid continuity window")
        identity = (row["key"], row["row_id"])
        if identity in identifiers:
            raise ValueError("duplicate continuity row")
        identifiers.add(identity)
        index.setdefault(row["key"], []).append((start, end, row))
    for windows in index.values():
        windows.sort(key=lambda item: item[0])
        for previous, current in zip(windows, windows[1:], strict=False):
            if previous[1] is None or current[0] < previous[1]:
                raise ValueError("overlapping continuity windows")
    if len(_CACHE) >= 16:
        _CACHE.clear()
    cached = _Catalog(tuple(data), index)
    _CACHE[digest] = cached
    return cached


def load_continuity_overlay(root: Path, *, expected_digest: str | None = None) -> tuple[dict, ...]:
    """Load the catalog, rejecting malformed or overlapping decisions."""
    path = Path(root) / "docs/rdd-continuity-decisions.json"
    return copy.deepcopy(_load_continuity_catalog(path, expected_digest=expected_digest).rows)


def select_continuity_overlay(rows: tuple[dict, ...] | _Catalog, key: str, as_of: date) -> dict | None:
    """Select one validated decision by its half-open window."""
    if isinstance(rows, _Catalog):
        matches = [
            row for start, end, row in rows.index.get(key, ()) if start <= as_of and (end is None or as_of < end)
        ]
        if len(matches) > 1:
            raise ValueError("ambiguous continuity decision")
        return copy.deepcopy(matches[0]) if matches else None
    matches = [
        row
        for row in rows
        if row["key"] == key
        and _date(row["effective_start"]) <= as_of
        and (row["effective_end"] == "ongoing" or as_of < _date(row["effective_end"]))
    ]
    if len(matches) > 1:
        raise ValueError("ambiguous continuity decision")
    return matches[0] if matches else None
