"""Specification operations: the text, the traceability table, one ID with its code and tests, the decisions.

A client can walk from a requirement to the rule text, the code path and the test path. The operations read
repository files (`docs/spec/...`, `docs/institution/decisions.csv`) and use `scripts/trace.py` as a module, so
they show the same data as that script. When a file is absent (an installed package with no repository), the
answer of an operation of this module is 404 `not_found`. A caller that needs only a title (`names.resolve`) gets
the error `SpecificationFilesMissing`, so that an absent file never looks like an absent requirement. The health
check of the web application calls `installation_problem`.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import re
import threading
from pathlib import Path
from types import ModuleType
from typing import Any

from los.operations.registry import Call, NotFound, operation
from los.operations.spec_text import SPEC_FILE, load_spec_text, section_text

ROOT = Path(__file__).resolve().parents[3]
TRACE_SCRIPT = ROOT / "scripts" / "trace.py"
DECISIONS_FILE = ROOT / "docs" / "institution" / "decisions.csv"
DEFERRED_FILE = ROOT / "docs" / "spec" / "deferred.csv"
TESTS_DIR = ROOT / "tests"
MISSING = "the specification files are not in this installation"
CONTEXT_LINES = 3
NOTICE = (
    "These decisions are working assumptions for the demonstration. No lawyer reviewed them. "
    "A counsel must review them before any real use."
)
_HEADING = re.compile(r"^(#+)\s+(.*?)\s*$")
_TRACE_LOCK = threading.Lock()
_TRACE_CACHE: tuple[tuple, ModuleType, Any] | None = None


class SpecificationFilesMissing(RuntimeError):
    """The installation is not complete. This is a fault of the installation, not an absent requirement."""


def _trace_module() -> ModuleType:
    """Load `scripts/trace.py` from its path. Do not copy its logic."""
    if not TRACE_SCRIPT.exists() or not SPEC_FILE.exists():
        raise SpecificationFilesMissing(MISSING)
    spec = importlib.util.spec_from_file_location("los_trace_script", TRACE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    # A timestamp-based bytecode cache can miss a same-second script replacement.
    exec(compile(TRACE_SCRIPT.read_bytes(), str(TRACE_SCRIPT), "exec", dont_inherit=True), module.__dict__)
    return module


def _trace_or_not_found() -> ModuleType:
    """The trace module for a trace operation. Its answer for an absent file is 404."""
    try:
        return _trace_module()
    except SpecificationFilesMissing as error:
        raise NotFound(str(error)) from error


def _trace_signature() -> tuple:
    """Identify all inputs that Trace reads, including file membership and permissions."""
    paths = [TRACE_SCRIPT, SPEC_FILE, DEFERRED_FILE]
    for folder, suffix in ((ROOT / "src", "*.py"), (ROOT / "tests", "*.py"), (ROOT / "data" / "reference", "*.csv")):
        if folder.exists():
            paths.extend(folder.rglob(suffix))
    signature = []
    for path in sorted(set(paths)):
        try:
            stat = path.stat()
        except FileNotFoundError:
            signature.append((str(path), None))
        else:
            digest = hashlib.sha256(path.read_bytes()).digest() if path.is_file() else None
            signature.append(
                (
                    str(path),
                    stat.st_dev,
                    stat.st_ino,
                    stat.st_mode,
                    stat.st_uid,
                    stat.st_gid,
                    stat.st_size,
                    stat.st_mtime_ns,
                    stat.st_ctime_ns,
                    digest,
                )
            )
    return tuple(signature)


def _cached_trace():
    """Reuse one trace only while its inputs match. Serialize builds and validate after each build."""
    global _TRACE_CACHE
    with _TRACE_LOCK:
        for _ in range(3):
            signature = _trace_signature()
            if _TRACE_CACHE is not None and _TRACE_CACHE[0] == signature:
                return _TRACE_CACHE[1:]
            trace = _trace_or_not_found()
            tracer = trace.Trace()
            if signature == _trace_signature():
                _TRACE_CACHE = (signature, trace, tracer)
                return trace, tracer
        raise RuntimeError("the trace inputs changed during each build")


def installation_problem() -> str | None:
    """Why the specification pages cannot work, or `None`. The text holds no path. It reads each time."""
    if not all(path.exists() for path in (DECISIONS_FILE, DEFERRED_FILE, TESTS_DIR)):
        return MISSING
    try:
        trace = _trace_module()
        if not trace.spec_ids(SPEC_FILE.read_text(encoding="utf-8")):
            return "the specification file has no ID"
    except Exception:  # each reason to fail the load makes the product not healthy
        return MISSING
    return None


def _slug(heading: str) -> str:
    text = re.sub(r"[`*_]", "", heading).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s", "-", text.strip())


def _headings(text: str) -> list[dict]:
    items = []
    seen: dict[str, int] = {}
    in_fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        found = None if in_fence else _HEADING.match(line)
        if found:
            slug = _slug(found.group(2))
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            anchor = slug if count == 0 else f"{slug}-{count}"
            items.append({"level": len(found.group(1)), "title": found.group(2), "anchor": anchor})
    return items


def _state(trace: ModuleType, tracer, spec_id: str) -> str:
    state = tracer.state(spec_id)
    if state == "deferred":
        state = f"deferred: {tracer.deferred[spec_id]}"
    return state


@operation("spec.document", "GET", "/spec", summary="Read the specification as Markdown with its list of headings")
def spec_document(call: Call) -> dict:
    """Result: `{"markdown": the text of the specification, "headings": [{"level", "title", "anchor"}]}`. The
    anchors follow the GitHub rule. 404 when the file is not in this installation."""
    if not SPEC_FILE.exists():
        raise NotFound("the specification file is not in this installation")
    text = load_spec_text()
    return {"markdown": text, "headings": _headings(text)}


@operation("spec.trace", "GET", "/trace", summary="Show the traceability table: each ID with its code and tests")
def spec_trace(call: Call) -> dict:
    """Result: `{"items": [{"spec_id", "kind", "title", "state", "code": [file], "tests": [file]}]}`. `state` is
    `done`, `deferred: <reason>` or `missing: <what>`. Open issues and events are not listed. 404 when the
    repository files are not in this installation."""
    trace, tracer = _cached_trace()
    items = []
    for spec_id, title in tracer.ids.items():
        kind = trace.kind_of(spec_id)
        if kind in ("OI", "EV"):
            continue
        items.append(
            {
                "spec_id": spec_id,
                "kind": kind,
                "title": title,
                "state": _state(trace, tracer, spec_id),
                "code": sorted(tracer.code.get(spec_id, ())),
                "tests": sorted(tracer.tests.get(spec_id, ())),
            }
        )
    return {"items": items}


def _spec_lines(spec_id: str, text: str) -> str:
    """The text of the specification for one ID: the section of a heading, or the line of a row or a bullet."""
    lines = text.splitlines()
    for line in lines:
        if line.startswith(f"#### {spec_id} "):
            return section_text(text, f"#### {spec_id} ")
    found = [line for line in lines if line.startswith((f"| {spec_id} |", f"- **{spec_id}.**", f"- **{spec_id} ("))]
    return "\n".join(found)


def _marker_lines(path: Path, spec_id: str) -> list[dict]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    pattern = re.compile(rf"[\"']{re.escape(spec_id)}[\"']")
    found = []
    for index, line in enumerate(lines):
        if pattern.search(line):
            start = max(0, index - CONTEXT_LINES)
            found.append(
                {
                    "line": index + 1,
                    "text": "\n".join(lines[start : index + CONTEXT_LINES + 1]),
                    "first_line": start + 1,
                }
            )
    return found


def _data_rows(spec_id: str, trace: ModuleType) -> list[dict]:
    rows = []
    folder = ROOT / "data" / "reference"
    for path in sorted(folder.rglob("*.csv")):
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if spec_id in re.findall(trace.ID_TEXT, row.get("spec_id") or ""):
                    rows.append({"file": str(path.relative_to(ROOT)), "row": dict(row)})
    return rows


@operation(
    "spec.trace_item", "GET", "/trace/{spec_id}", summary="Show one specification ID with its text, code and tests"
)
def spec_trace_item(call: Call) -> dict:
    """Result: `{"spec_id", "kind", "title", "state", "text": Markdown of the specification text, "code":
    [{"file", "markers": [{"line", "first_line", "text"}]}], "data": [{"file", "row": {column: text}}], "tests":
    [{"file", "markers": [...]}]}`. `text` of a marker is the lines around the marker. 404 for an ID that the
    specification does not define."""
    spec_id = call.path["spec_id"]
    trace, tracer = _cached_trace()
    if spec_id not in tracer.ids:
        raise NotFound(f"the specification has no ID {spec_id}")
    data = _data_rows(spec_id, trace)
    data_files = {item["file"] for item in data}
    code = [
        {"file": file, "markers": _marker_lines(ROOT / file, spec_id)}
        for file in sorted(tracer.code.get(spec_id, ()))
        if file not in data_files
    ]
    tests = [
        {"file": file, "markers": _marker_lines(ROOT / file, spec_id)} for file in sorted(tracer.tests.get(spec_id, ()))
    ]
    return {
        "spec_id": spec_id,
        "kind": trace.kind_of(spec_id),
        "title": tracer.ids[spec_id],
        "state": _state(trace, tracer, spec_id),
        "text": _spec_lines(spec_id, SPEC_FILE.read_text(encoding="utf-8")),
        "code": code,
        "data": data,
        "tests": tests,
    }


@operation(
    "spec.decisions",
    "GET",
    "/institution/decisions",
    summary="List the institution decisions with their sources (working assumptions)",
)
def institution_decisions(call: Call) -> dict:
    """Result: `{"notice": text, "items": [{"id", "question", "decision", "value", "unit", "basis", "confidence",
    "review_needed", "sources": [{"name", "url", "accessed_on"}]}]}`. A decision has one or more sources. 404 when
    the file is not in this installation."""
    if not DECISIONS_FILE.exists():
        raise NotFound("the decisions file is not in this installation")
    items: dict[str, dict] = {}
    with DECISIONS_FILE.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            item = items.setdefault(
                row["id"],
                {
                    "id": row["id"],
                    "question": "",
                    "decision": "",
                    "value": "",
                    "unit": "",
                    "basis": "",
                    "confidence": "",
                    "review_needed": "",
                    "sources": [],
                },
            )
            for key in ("question", "decision", "value", "unit", "basis", "confidence", "review_needed"):
                if row.get(key) and not item[key]:
                    item[key] = row[key]
            if row.get("source_name") or row.get("source_url"):
                item["sources"].append(
                    {"name": row["source_name"], "url": row["source_url"], "accessed_on": row["accessed_on"]}
                )
    return {"notice": NOTICE, "items": list(items.values())}
