"""Verify and install a locally supplied Foundation release.

Installation uses a private staging directory on the destination filesystem.
If publication is interrupted, a .rdd-install-* directory may retain the old
pair. Restore both files from its backup directory before using the release.
The checker never repairs an interrupted install.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import stat
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath
from typing import Literal

from los.rdd_continuity import _load_continuity_catalog, select_continuity_overlay

_CONTINUITY_BUNDLE = "656d8deccb9890f80864420ed8385ad3e949b64575066018edac330c0fe849c5"
_CONTINUITY_REVISION = "af2ac41293de11b5ca9efdbb37f753f1e1826935"
_CONTINUITY_DIGEST = "db78e14ab3f3080bdafda2966de126c34d1d20c9848595aad8bde68f61fb3909"
_TRUSTED_CONTINUITY_ROOT = Path(__file__).resolve().parents[2]
_SCOPED_CONTINUITY_CONTRACTS = {
    "policy.native.role_catalog": "e1dfb4600cb0f7ae4987576319a1f3bf3e2cb20eac4d76bdc443361b6db28101",
    "policy.native.office_closures": "b084fdfe42fbfdaa142a35bb3bd49abb8d73744011929d3c658371f1e8ef5764",
}
_SCOPED_CONTINUITY_FIELDS = ("key", "selector", "unit", "type", "scope", "kind", "rows")
_SOURCE_ONLY = frozenset(
    {
        "atr.qm.annual_amounts",
        "atr.qm.points_fees_tiers",
        "atr.qm.rate_spread_tiers",
        "reference.atr.native_dti_agreement_tolerance_points",
        "reference.atr.native_residual_agreement_tolerance_dollars",
        "hvcre.appendix_a.ltv_limits",
        "cev.fca.income_capacity_threshold",
        "fcra.risk_pricing.notice_timing",
        "fcra.information_request.timing",
        "fcra.credit_score.maximum_key_factors",
        "vmi.dwelling.maximum_units",
        "respa.temporary_and_vacant.coverage",
        "reference.fzd.native_notice_lead_days",
        "mla.consumer_credit.installments",
        "mla.mapr.maximum",
        "mla.covered_borrower.safe_harbor_timing",
        "mla.compliance_dates",
    }
)
_LOCAL_CONTINUITY = {
    "policy.native.cev_board_adoption": ("event_date", "none", "object"),
    "hpml.apor.synthetic_schedule": ("rate_set_date", "none", "object"),
    "atr.qm.small_creditor.asset_threshold.grace": ("consummation_date", "none", "object"),
}

_HEX = re.compile(r"[0-9a-f]{64}\Z")
_REVISION = re.compile(r"[0-9a-f]{40}\Z")
SUPPORTED_SCHEMA_SHA256 = frozenset({"0c5342e328c2a158204009d4195f5e8f40523dd28e68f02e90e0b619b068e9a8"})
_LOCK_FIELDS = {
    "format_version",
    "foundation_revision",
    "bundle_id",
    "manifest_sha256",
    "config_sha256",
    "authority_sha256",
    "contract_version",
    "schema_sha256",
}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()


def _json(data: bytes) -> object:
    def unique(pairs: list[tuple[str, object]]) -> dict:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    try:
        result = json.loads(
            data, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError())
        )
        if _canonical(result) != data:
            raise ValueError("noncanonical JSON")
        return result
    except (UnicodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("invalid JSON") from exc


# Private entries are never returned to callers. Each is addressed by the
# digest of the exact bytes read, not by a path or filesystem metadata.
_READ_CACHE: dict[str, tuple[object, object, dict]] = {}


def _cached_document(raw: bytes, digest: str) -> tuple[object, object, dict]:
    cached = _READ_CACHE.get(digest)
    if cached is None:
        document = _json(raw)
        core_digest = _sha(_canonical(document["core"])) if isinstance(document, dict) and "core" in document else None
        index: dict = {}
        if isinstance(document, dict) and isinstance(document.get("core"), dict):
            for entry in document["core"]["files"]:
                index.setdefault(("file", entry.get("path")), []).append(entry)
        if isinstance(document, dict) and isinstance(document.get("settings"), list):
            for setting in document["settings"]:
                index.setdefault(("setting", setting.get("key")), []).append(setting)
        cached = (document, core_digest, index)
        if len(_READ_CACHE) >= 32:
            _READ_CACHE.clear()
        _READ_CACHE[digest] = cached
    return cached


def _name(name: object) -> str:
    if (
        not isinstance(name, str)
        or not name
        or name.startswith("/")
        or "\\" in name
        or ":" in name
        or any(ord(c) < 32 or ord(c) == 127 for c in name)
        or any(part in ("", ".", "..") for part in name.split("/"))
        or PurePosixPath(name).as_posix() != name
    ):
        raise ValueError("unsafe release path")
    return name


def _regular(path: Path) -> None:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"not a regular file: {path.name}")


def _digest(path: Path) -> tuple[int, str]:
    _regular(path)
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            size += len(chunk)
            h.update(chunk)
    return size, h.hexdigest()


def verify_release(
    root: Path,
    *,
    expected_revision: str | None = None,
    expected_lock_sha256: str | None = None,
    strict_root: bool = False,
    _publishing: bool = False,
) -> dict:
    """Check the complete physical payload and its canonical lock and manifest."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("unsafe release root")
    if not _publishing and (root / ".rdd-install-pending" / "publishing").exists():
        raise ValueError("interrupted installation; restore the saved pair")
    if strict_root and {p.name for p in root.iterdir()} != {"suite.lock.json", "suite_data"}:
        raise ValueError("unexpected release root entries")
    lock_path, payload = root / "suite.lock.json", root / "suite_data"
    _regular(lock_path)
    lock_bytes = lock_path.read_bytes()
    if expected_lock_sha256 is not None and _sha(lock_bytes) != expected_lock_sha256:
        raise ValueError("trusted lock digest mismatch")
    lock = _json(lock_bytes)
    if not isinstance(lock, dict) or set(lock) != _LOCK_FIELDS:
        raise ValueError("invalid lock fields")
    if (
        lock["format_version"] != "1"
        or lock["contract_version"] not in ("1.0", "1.1", "1.2", "1.3")
        or not isinstance(lock["foundation_revision"], str)
        or not _REVISION.fullmatch(lock["foundation_revision"])
        or (expected_revision is not None and lock["foundation_revision"] != expected_revision)
        or any(
            not isinstance(lock[k], str) or not _HEX.fullmatch(lock[k])
            for k in ("bundle_id", "manifest_sha256", "config_sha256", "authority_sha256", "schema_sha256")
        )
    ):
        raise ValueError("unsupported release or revision")
    if lock["schema_sha256"] not in SUPPORTED_SCHEMA_SHA256:
        raise ValueError("unsupported lending schema")
    if payload.is_symlink() or not payload.is_dir():
        raise ValueError("unsafe payload root")
    manifest_path = payload / "manifest.json"
    _regular(manifest_path)
    raw = manifest_path.read_bytes()
    manifest = _json(raw)
    if not isinstance(manifest, dict) or set(manifest) != {"core", "bundle_id"}:
        raise ValueError("invalid manifest")
    core = manifest["core"]
    if not isinstance(core, dict) or set(core) != {
        "format_version",
        "foundation_revision",
        "contract_version",
        "native_pins",
        "files",
    }:
        raise ValueError("invalid manifest core")
    if (
        _sha(raw) != lock["manifest_sha256"]
        or _sha(_canonical(core)) != lock["bundle_id"]
        or manifest["bundle_id"] != lock["bundle_id"]
        or any(core[k] != lock[k] for k in ("format_version", "foundation_revision", "contract_version"))
    ):
        raise ValueError("release identity mismatch")
    entries = core["files"]
    if not isinstance(entries, list):
        raise ValueError("invalid manifest entries")
    names = []
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"path", "bytes", "sha256"}
            or type(entry["bytes"]) is not int
            or entry["bytes"] < 0
            or not isinstance(entry["sha256"], str)
            or not _HEX.fullmatch(entry["sha256"])
        ):
            raise ValueError("invalid manifest entry")
        names.append(_name(entry["path"]))
    if names != sorted(set(names)) or "manifest.json" in names:
        raise ValueError("duplicate or unordered payload paths")
    files, directories = set(), set()
    for path in payload.rglob("*"):
        name = _name(path.relative_to(payload).as_posix())
        mode = path.lstat().st_mode
        if stat.S_ISREG(mode):
            files.add(name)
        elif stat.S_ISDIR(mode):
            directories.add(name)
        else:
            raise ValueError("unsafe payload entry")
    expected_dirs = {str(parent) for name in names for parent in PurePosixPath(name).parents if str(parent) != "."}
    if files != set(names) | {"manifest.json"} or directories != expected_dirs:
        raise ValueError("unexpected or missing payload")
    for entry in entries:
        if _digest(payload / entry["path"]) != (entry["bytes"], entry["sha256"]):
            raise ValueError(f"payload digest mismatch: {entry['path']}")
    for field, name in (
        ("config_sha256", "config/lending.yaml"),
        ("authority_sha256", "authorities/index.json"),
        ("schema_sha256", "schemas/lending.schema.json"),
    ):
        if _digest(payload / name)[1] != lock[field]:
            raise ValueError(f"lock mismatch: {field}")
    return lock


def project_reference(root: Path, *, write: bool = False) -> int:
    """Check or restore exported reference files and check bound historical inputs.

    Excluded files are not generated: their pinned digests preserve the native
    actor bindings and the historical decision record until they are migrated.
    """
    root = Path(root)
    verify_release(root)
    payload = root / "suite_data"
    entries = _json((payload / "projections/native-files.json").read_bytes())
    exclusions = _json((payload / "projections/native-exclusions.json").read_bytes())
    exported = {}
    for entry in entries:
        name = entry["native_path"]
        if entry["repository"] == "los" and name.startswith("data/reference/"):
            _name(name)
            source = _name(entry["projection_path"])
            if name in exported or _digest(payload / source)[1] != entry["sha256"]:
                raise ValueError(f"invalid native projection: {name}")
            exported[name] = payload / source
    protected = {}
    for entry in exclusions:
        name = entry["native_path"]
        if entry["repository"] == "los" and name in {
            "data/reference/delegations.csv",
            "docs/institution/decisions.csv",
        }:
            if name in protected or entry["status"] != "not_exported":
                raise ValueError(f"invalid historical input: {name}")
            protected[name] = entry["sha256"]
    if set(protected) != {"data/reference/delegations.csv", "docs/institution/decisions.csv"}:
        raise ValueError("missing historical input binding")
    reference = root / "data/reference"
    for name, digest in protected.items():
        path = reference / "delegations.csv" if name == "data/reference/delegations.csv" else root / name
        if _digest(path)[1] != digest:
            raise ValueError(f"historical input mismatch: {name}")
    sealed = {
        "data/reference/hmda_fig_conditions_57_95.json",
        "data/reference/hmda_fig_conditions_edges.json",
        "data/reference/hmda_fig_layout_2026_2027.json",
        "data/reference/hmda_fig_published_edits.json",
        "data/reference/system_tables.d/README.md",
    }
    baseline = json.loads((payload / "inventory/baseline.json").read_bytes())["files"]
    records = [item for item in baseline if item["repository"] == "los" and item["path"] in sealed]
    if len(records) != len(sealed) or {item["path"] for item in records} != sealed:
        raise ValueError("missing sealed reference evidence")
    for item in records:
        if _digest(root / item["path"]) != (item["bytes"], item["sha256"]):
            raise ValueError(f"sealed reference mismatch: {item['path']}")
    optional = {
        "data/reference/system_tables.d/rdd.csv": ["table", "column", "description"],
        "data/reference/attributes.d/rdd-pricing.csv": [
            "entity",
            "attribute",
            "type",
            "code_set",
            "obligation_class",
            "spec_id",
            "spec_section",
            "label",
            "help",
        ],
        "data/reference/attributes.d/rdd-ybs.csv": [
            "entity",
            "attribute",
            "type",
            "code_set",
            "obligation_class",
            "spec_id",
            "spec_section",
            "label",
            "help",
        ],
        "data/reference/entities.d/rdd-pricing.csv": ["entity", "parents", "spec_section", "restricted", "description"],
    }
    expected = set(exported) | {"data/reference/delegations.csv"} | sealed
    actual = {p.relative_to(root).as_posix() for p in reference.rglob("*") if p.is_file() or p.is_symlink()}
    missing = expected - actual
    unexpected = actual - expected - set(optional)
    if unexpected or (missing and (not write or not missing <= set(exported))):
        raise ValueError(f"unexpected or missing reference files: {sorted(unexpected | missing)}")
    for name in sorted(actual & set(optional)):
        path = root / name
        _regular(path)
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            if reader.fieldnames != optional[name]:
                raise ValueError(f"invalid schema fragment: {name}")
            for row in reader:
                if None in row or any(value is None for value in row.values()) or not row[optional[name][0]]:
                    raise ValueError(f"invalid schema fragment: {name}")
    settings = _json((payload / "projections/los.json").read_bytes())["settings"]
    lending = _json((payload / "config/lending.json").read_bytes())["settings"]
    matches = [s for s in settings if s["key"] == "policy.native.role_wide_delegations"]
    if len(matches) != 1 or len(matches[0]["rows"]) != 1 or matches[0]["rows"][0]["status"] != "known":
        raise ValueError("missing role-wide delegation evidence")
    with (reference / "delegations.csv").open(encoding="utf-8", newline="") as stream:
        native = list(csv.DictReader(stream))
    evidence = matches[0]["rows"][0]["value"]
    if {row["delegation_id"] for row in evidence} != {
        row["delegation_id"] for row in native if not row["user_id"]
    } or len(evidence) != sum(not row["user_id"] for row in native):
        raise ValueError("incomplete role-wide delegation evidence")
    for row in evidence:
        candidate = next((item for item in native if item["delegation_id"] == row["delegation_id"]), None)
        if candidate is None or candidate["user_id"] or row["actor_scope"] != "role_wide":
            raise ValueError("role-wide delegation mismatch")
        for key in ("role", "max_exposure", "weakest_risk_rating", "can_approve_exceptions"):
            if candidate[key] != row[key]:
                raise ValueError("role-wide delegation mismatch")
        for key in ("effective_from", "effective_to"):
            if candidate[key] != row["native_" + key]:
                raise ValueError("role-wide delegation date mismatch")
    rendered = {}
    for name, source in sorted(exported.items()):
        target = root / name
        for parent in target.relative_to(root).parents:
            directory = root / parent
            if directory.exists() and not stat.S_ISDIR(directory.lstat().st_mode):
                raise ValueError(f"unsafe reference directory: {parent}")
        if target.exists() or target.is_symlink():
            _regular(target)
        content = source.read_bytes()
        if name == "data/reference/parameters/base.csv":
            content = project_base_parameters(content, settings)
        elif name == "data/reference/parameters/d04-scorecard.csv":
            content = project_scorecard_parameters(content, settings)
        elif name == "data/reference/holidays.csv":
            check_trid_holiday_projection(content, settings)
            check_d19_calendar_defaults(content, settings, lending)
        rendered[target] = content
    for target, content in rendered.items():
        if write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        elif target.read_bytes() != content:
            raise ValueError(f"reference projection mismatch: {target.relative_to(root)}")
    return len(exported)


def check_d19_calendar_defaults(native: bytes, settings: list[dict], lending: list[dict]) -> None:
    """Check only the supported default calendar, not actual institution closures."""
    from datetime import timedelta

    from los.calendars import BD_G, BD_P, CD, Calendars, is_business_day

    expected = {
        "creditor_open_days": "Monday through Friday",
        "holidays_closures": "exclude observed holidays and dated office closures",
        "precise_calendar_separate": "precise business days and calendar days separate",
    }
    for suffix, value in expected.items():
        key = "lender.d19." + suffix
        projected = [item for item in settings if item.get("key") == key]
        source = [item for item in lending if item.get("key") == key]
        fields = ("key", "kind", "scope", "selector", "type", "unit", "rows")
        if (
            len(projected) != 1
            or len(source) != 1
            or any(projected[0].get(field) != source[0].get(field) for field in fields)
            or source[0].get("reference") != "D19"
            or "los" not in source[0].get("consumers", [])
            or tuple(projected[0].get(field) for field in ("kind", "scope", "selector", "type", "unit"))
            != ("policy", "lender_decision.d19." + suffix, "event_date", "text", "none")
        ):
            raise ValueError(f"missing or incompatible D19 default: {key}")
        rows = projected[0].get("rows")
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError(f"unsupported D19 default rows: {key}")
        row = rows[0]
        if any(
            row.get(field) != expected_value
            for field, expected_value in {
                "id": "d19-" + suffix.replace("_", "-"),
                "start": "2027-03-03",
                "end": "ongoing",
                "status": "known",
                "owner": "fictional_lender",
                "predecessor": "",
                "decisions": ["D19"],
                "value": value,
            }.items()
        ):
            raise ValueError(f"unsupported D19 default row: {key}")

    rows = csv.DictReader(io.StringIO(native.decode("utf-8")), strict=True)
    holidays = {
        date.fromisoformat(row["date"]): date.fromisoformat(row["observed_date"] or row["date"]) for row in rows
    }
    closure = date(2027, 3, 10)  # Synthetic only; this is not a recorded institutional closure.
    calendar = Calendars(holidays=holidays, office_closed=frozenset({closure}))
    monday = date(2027, 3, 1)
    for offset in range(7):
        day = monday + timedelta(days=offset)
        if is_business_day(day, BD_G, calendar) != (offset < 5) or not is_business_day(day, CD, calendar):
            raise ValueError("D19 weekday and calendar-day defaults differ")
    observed, legal = date(2026, 7, 3), date(2026, 7, 4)
    if (
        holidays.get(legal) != observed
        or is_business_day(observed, BD_G, calendar)
        or not is_business_day(observed, BD_P, calendar)
        or is_business_day(legal, BD_P, calendar)
        or not is_business_day(legal, CD, calendar)
        or is_business_day(closure, BD_G, calendar)
        or not is_business_day(closure, BD_P, calendar)
        or not is_business_day(closure, CD, calendar)
    ):
        raise ValueError("D19 observed, closure and precise calendar defaults differ")


def check_trid_holiday_projection(native: bytes, settings: list[dict]) -> None:
    """Require the native legal-date column to match the released annual dates."""
    key = "trid.precise.legal_holidays"
    matches = [item for item in settings if item["key"] == key]
    fields = ("kind", "scope", "selector", "type", "unit")
    expected = ("interpretation", "trid_precise_business_day", "event_date", "calendar", "none")
    if len(matches) != 1 or tuple(matches[0][field] for field in fields) != expected:
        raise ValueError("missing or incompatible TRID legal holiday projection")
    released = set()
    years = set()
    for row in matches[0]["rows"]:
        start = date.fromisoformat(row["start"])
        if (
            start.year in years
            or start != date(start.year, 1, 1)
            or row["end"] != date(start.year + 1, 1, 1).isoformat()
            or row["status"] != "known"
            or not isinstance(row["value"], list)
            or not row["value"]
        ):
            raise ValueError("unsupported TRID legal holiday year")
        years.add(start.year)
        for raw in row["value"]:
            holiday = date.fromisoformat(raw)
            if raw != holiday.isoformat() or holiday.year != start.year or holiday in released:
                raise ValueError("invalid or duplicate TRID legal holiday date")
            released.add(holiday)
    native_rows = csv.DictReader(io.StringIO(native.decode("utf-8")), strict=True)
    legal = [date.fromisoformat(row["date"]) for row in native_rows]
    if not released or len(legal) != len(released) or set(legal) != released:
        raise ValueError("TRID legal holiday dates disagree with the native reference")


_INTEGER = r"(?:0|[1-9][0-9]*)"

# Native parameter contracts for the D04 scorecard file (decision P-15).
_SCORECARD_PARAMETERS = (
    (
        "scorecard_enabled",
        ("policy", "review_date", "boolean", "none"),
        ("institution", "Bool", "", "P-15"),
        r"(?:true|false)",
    ),
    (
        "scorecard_max_amount",
        ("policy", "review_date", "decimal", "USD"),
        ("institution", "Money", "USD", "P-15"),
        rf"{_INTEGER}\.[0-9]{{2}}",
    ),
    (
        "scorecard_approve_min_score",
        ("policy", "review_date", "integer", "count"),
        ("institution", "Int", "points", "P-15"),
        _INTEGER,
    ),
    (
        "scorecard_refer_min_score",
        ("policy", "review_date", "integer", "count"),
        ("institution", "Int", "points", "P-15"),
        _INTEGER,
    ),
)


def project_scorecard_parameters(native: bytes, settings: list[dict]) -> bytes:
    """Project the four D04 scorecard settings from their dated registry rows."""
    return _project_parameters(native, settings, _SCORECARD_PARAMETERS)


def project_base_parameters(native: bytes, settings: list[dict]) -> bytes:
    """Project supported base parameters from their dated registry rows."""
    integer = _INTEGER
    parameters = (
        (
            "ybs_young_max_age",
            ("adoption", "origination_date", "integer", "year"),
            ("regulatory", "Int", "years", "P-5"),
            integer,
        ),
        (
            "ybs_beginning_max_years",
            ("adoption", "origination_date", "integer", "year"),
            ("regulatory", "Int", "years", "P-5"),
            integer,
        ),
        (
            "ybs_small_max_income",
            ("adoption", "origination_date", "decimal", "USD"),
            ("regulatory", "Money", "USD", "P-5"),
            rf"{integer}\.[0-9]{{2}}",
        ),
        (
            "deadline_warning_lead_days",
            ("policy", "review_date", "integer", "day"),
            ("institution", "Int", "calendar days", "P-10"),
            integer,
        ),
        (
            "internal_hold_limit_pct",
            ("policy", "effective_date", "decimal", "percent"),
            ("institution", "Decimal", "percent of the lending limit base", "P-9"),
            rf"{integer}(?:\.[0-9]+)?",
        ),
    )
    return _project_parameters(native, settings, parameters)


def _project_parameters(native: bytes, settings: list[dict], parameters: tuple) -> bytes:
    source = io.StringIO(native.decode("utf-8"), newline="")
    records = list(csv.reader(source, strict=True))
    header = records[0]
    if header != [
        "parameter",
        "scope",
        "value",
        "type",
        "unit",
        "effective_from",
        "effective_to",
        "mark",
        "source",
        "decision",
    ]:
        raise ValueError("invalid base parameter columns")
    setting_fields = ("kind", "scope", "selector", "type", "unit")
    for name, contract, native_contract, value_pattern in parameters:
        kind, selector, value_type, unit = contract
        native_scope, native_type, native_unit, decision = native_contract
        matches = [item for item in settings if item["key"] == f"policy.native.{name}"]
        expected = (kind, f"native_parameter.{name}", selector, value_type, unit)
        if len(matches) != 1 or tuple(matches[0][field] for field in setting_fields) != expected:
            raise ValueError(f"invalid {decision} setting metadata: {name}")
        rows = matches[0]["rows"]
        if len(rows) != 1 or rows[0]["status"] != "known" or rows[0]["end"] != "ongoing":
            raise ValueError(f"{decision} setting is unknown or has an unsupported window: {name}")
        value = rows[0]["value"]
        if not isinstance(value, str) or not re.fullmatch(value_pattern, value):
            raise ValueError(f"invalid {decision} {value_type} value: {name}")
        try:
            date.fromisoformat(rows[0]["start"])
        except (TypeError, ValueError):
            raise ValueError(f"invalid {decision} effective date: {name}") from None
        if name.endswith("_pct") and not 0 <= Decimal(value) <= 100:
            raise ValueError(f"invalid {decision} percent range: {name}")
        selected = [row for row in records[1:] if row and row[0] == name]
        if len(selected) != 1 or len(selected[0]) != len(header):
            raise ValueError(f"missing or duplicate {decision} parameter: {name}")
        row = selected[0]
        metadata = [native_type, native_unit, rows[0]["start"], "", "P"]
        if row[1] != native_scope or row[3:8] != metadata or row[9] != decision:
            raise ValueError(f"{decision} native metadata does not match registry: {name}")
        row[2] = value
    output = io.StringIO(newline="")
    csv.writer(output, lineterminator="\n").writerows(records)
    return output.getvalue().encode("utf-8")


def select_setting(settings: list[dict], key: str, as_of: date, *, unit: str) -> object | None:
    """Select a known value in a half-open window, or return None for unknown.

    This selector does not replace existing readers. Those need individual
    migration and evidence that their event date and unit have the same meaning.
    """
    found = [setting for setting in settings if setting["key"] == key]
    if len(found) != 1:
        raise ValueError(f"missing or duplicate setting: {key}")
    setting = found[0]
    if setting["unit"] != unit:
        raise ValueError(f"unit mismatch: {key}")
    selected = []
    for row in setting["rows"]:
        if row["start"] in (None, "", "unknown") or row["end"] in (None, "", "unknown"):
            return None
        start = date.fromisoformat(row["start"])
        end = None if row["end"] == "ongoing" else date.fromisoformat(row["end"])
        if end is not None and end <= start:
            raise ValueError(f"invalid date window: {key}")
        if row["status"] not in ("known", "unknown"):
            raise ValueError(f"unsupported value status: {key}")
        if start <= as_of and (end is None or as_of < end):
            selected.append(row)
    if len(selected) > 1:
        raise ValueError(f"ambiguous setting: {key}")
    if not selected or selected[0]["status"] == "unknown":
        return None
    return selected[0]["value"]


@dataclass(frozen=True)
class SelectedSetting:
    """A typed value and the release row that supplied it."""

    key: str
    row_id: str
    bundle_id: str
    as_of: str
    selector: str
    unit: str
    value_type: str
    value: object
    source: str
    start: str
    end: str
    authority_class: str | None = None
    source_url: str | None = None
    verified_snapshot_date: str | None = None
    extrapolation_method: str | None = None
    counsel_review_required_before_production: bool | None = None


@dataclass(frozen=True)
class LocalParameterSelection:
    """A bounded native selection; a local change is not a released setting."""

    status: Literal["baseline", "local_unpublished", "review"]
    value: object = None
    version: int | None = None
    change_id: str | None = None


def select_approved_local_parameter(
    conn: sqlite3.Connection, *, name: str, as_of: date, baseline: SelectedSetting, observed_at: datetime
) -> LocalParameterSelection:
    """Compare one checked native baseline with an exact IC-7 approved local version.

    The caller supplies the earliest relevant observed instant and checks its own scope.
    This never changes the release or authorizes a different consumer to use the value.
    """
    from los.params import LOADER_USER, release_evidence
    from los.types import decode

    review = LocalParameterSelection("review")
    if (
        not isinstance(baseline, SelectedSetting)
        or baseline.key != "policy.native." + name
        or type(as_of) is not date
        or baseline.as_of != as_of.isoformat()
        or not isinstance(observed_at, datetime)
        or observed_at.utcoffset() is None
    ):
        return review
    try:
        local = conn.execute(
            "SELECT * FROM parameter WHERE parameter=? AND effective_from<=? "
            "AND (effective_to IS NULL OR effective_to>=?) ORDER BY effective_from DESC LIMIT 1",
            (name, as_of.isoformat(), as_of.isoformat()),
        ).fetchone()
        if local is None:
            return review
        version = local["parameter_version_id"]
        bundle, status, reads = release_evidence(
            conn, [{"name": name, "as_of": as_of.isoformat(), "version": str(version)}]
        )
        if bundle != baseline.bundle_id or len(reads) != 1 or reads[0]["release"] is None:
            return review
        released = reads[0]["release"]
        native_baseline = decode(released["value"], released["type"])
        if type(native_baseline) is not type(baseline.value) or native_baseline != baseline.value:
            return review
        inherited = ("parameter", "scope", "type", "unit", "mark", "decision")
        if any(str(local[k]) != str(released[k]) for k in inherited):
            return review
        value = decode(local["value"], local["type"])
        if type(value) is not type(native_baseline):
            return review
        if status == "matched":
            if any(str(local[k]) != str(released[k]) for k in ("value", "effective_from", "source")):
                return review
            return LocalParameterSelection("baseline", baseline.value, version)
        if status != "divergent":
            return review
        changes = conn.execute(
            "SELECT * FROM parameter_change WHERE parameter=? AND new_value=? AND effective_from=? "
            "AND status='approved' AND approved_by=? AND approved_at=? AND source=?",
            (
                name,
                local["value"],
                local["effective_from"],
                local["approved_by"],
                local["approved_at"],
                local["source"],
            ),
        ).fetchall()
        if len(changes) != 1:
            return review
        change = changes[0]
        if (
            not isinstance(change["proposed_by"], str)
            or not change["proposed_by"].strip()
            or not isinstance(change["approved_by"], str)
            or not change["approved_by"].strip()
            or change["approved_by"] == change["proposed_by"]
            or LOADER_USER in (change["proposed_by"], change["approved_by"])
            or not change["source"].strip()
        ):
            return review
        proposed = datetime.fromisoformat(change["proposed_at"])
        approved = datetime.fromisoformat(change["approved_at"])
        if proposed.utcoffset() is None or approved.utcoffset() is None or not proposed <= approved <= observed_at:
            return review
        return LocalParameterSelection("local_unpublished", value, version, change["change_id"])
    except (sqlite3.Error, KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return review


@dataclass(frozen=True)
class PolicyAdoption:
    """Authenticated adoption state; review carries no assumed history."""

    status: Literal["before_adoption", "active", "review"]
    key: str = ""
    as_of: str = ""
    bundle_id: str = ""
    first_row_id: str = ""
    first_start: str = ""
    selected: SelectedSetting | None = None
    source: str = ""


def _setting_value(value: object, value_type: str) -> object:
    if value_type == "text" and isinstance(value, str) and value:
        return value
    if value_type == "boolean" and value in ("true", "false"):
        return value == "true"
    if value_type == "integer" and isinstance(value, str) and re.fullmatch(r"-?(0|[1-9][0-9]*)", value):
        return int(value)
    if value_type == "decimal" and isinstance(value, str):
        try:
            result = Decimal(value)
            if result.is_finite():
                return result
        except InvalidOperation:
            pass
    if value_type == "object" and isinstance(value, dict):
        return value
    if value_type in ("table", "calendar") and isinstance(value, list):
        return value
    raise ValueError("invalid setting value type")


def _read_los_setting(
    conn: sqlite3.Connection,
    key: str,
    as_of: date,
    *,
    unit: str,
    selector: str,
    value_type: str,
    root: Path | None = None,
    policy_schedule: bool = False,
    _retention_expired_proof: bool = False,
) -> SelectedSetting | PolicyAdoption | bool | None:
    """Read a matched, admitted LOS row. Fail closed if any binding or evidence is unavailable.

    Hash the bound manifest and the exact two selected projection files on every read. Do not cache
    by file metadata: a file can be changed without changing its length or modification time.
    """
    if type(as_of) is not date or not all(isinstance(v, str) and v for v in (key, unit, selector, value_type)):
        return None
    root = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    try:
        bound = conn.execute(
            "SELECT r.bundle_id, r.lock_json FROM rdd_binding b JOIN rdd_release r ON r.bundle_id=b.bundle_id "
            "WHERE b.singleton=1"
        ).fetchone()
        if bound is None or (root / ".rdd-install-pending" / "publishing").exists():
            return None
        lock_path = root / "suite.lock.json"
        payload = root / "suite_data"
        if root.is_symlink() or payload.is_symlink() or not payload.is_dir():
            return None
        _regular(lock_path)
        lock_raw = lock_path.read_bytes()
        lock, _, _ = _cached_document(lock_raw, _sha(lock_raw))
        if (
            not isinstance(lock, dict)
            or set(lock) != _LOCK_FIELDS
            or lock != json.loads(bound[1])
            or lock.get("bundle_id") != bound[0]
            or lock.get("format_version") != "1"
            or lock.get("contract_version") not in ("1.0", "1.1", "1.2", "1.3")
            or lock.get("schema_sha256") not in SUPPORTED_SCHEMA_SHA256
        ):
            return None
        manifest_path = payload / "manifest.json"
        _regular(manifest_path)
        raw_manifest = manifest_path.read_bytes()
        manifest_digest = _sha(raw_manifest)
        if manifest_digest != lock["manifest_sha256"]:
            return None
        manifest, core_digest, manifest_index = _cached_document(raw_manifest, manifest_digest)
        core = manifest["core"]
        if (
            core_digest != bound[0]
            or manifest["bundle_id"] != bound[0]
            or any(core[k] != lock[k] for k in ("format_version", "foundation_revision", "contract_version"))
        ):
            return None

        def selected_file(name: str) -> object:
            entries = manifest_index.get(("file", name), [])
            if len(entries) != 1:
                raise ValueError("missing or duplicate manifest entry")
            path = payload / name
            if any(parent.is_symlink() for parent in (path.parent, path)):
                raise ValueError("unsafe projection path")
            _regular(path)
            raw = path.read_bytes()
            digest = _sha(raw)
            if len(raw) != entries[0]["bytes"] or digest != entries[0]["sha256"]:
                raise ValueError("projection digest mismatch")
            return _cached_document(raw, digest)

        projection, _, projection_index = selected_file("projections/los.json")
        config, _, config_index = selected_file("config/lending.json")
        if (
            projection["consumer"] != "los"
            or not isinstance(projection["settings"], list)
            or not isinstance(config["settings"], list)
        ):
            return None
        projected = projection_index.get(("setting", key), [])
        approved = config_index.get(("setting", key), [])
        local = key in _LOCAL_CONTINUITY
        source_only = key in _SOURCE_ONLY
        if len(projected) > 1 or len(approved) > 1:
            return None
        if local:
            if projected or approved or (selector, unit, value_type) != _LOCAL_CONTINUITY[key]:
                return None
            item = authority = None
        elif len(approved) == 1 and (len(projected) == 1 or source_only):
            authority = approved[0]
            item = projected[0] if projected else authority
        else:
            return None
        if not local and (
            ("los" not in authority["consumers"] and not (source_only and not projected))
            or item["selector"] != selector
            or item["unit"] != unit
            or item["type"] != value_type
            or any(item[k] != authority[k] for k in ("key", "selector", "unit", "type", "scope", "kind", "rows"))
        ):
            return None

        def continuity() -> SelectedSetting | None:
            if policy_schedule or lock["foundation_revision"] != _CONTINUITY_REVISION:
                return None
            overlay_root = root
            if bound[0] != _CONTINUITY_BUNDLE:
                expected = _SCOPED_CONTINUITY_CONTRACTS.get(key)
                if (
                    expected is None
                    or local
                    or source_only
                    or _sha(_canonical({name: item[name] for name in _SCOPED_CONTINUITY_FIELDS})) != expected
                    or _sha(_canonical({name: authority[name] for name in _SCOPED_CONTINUITY_FIELDS})) != expected
                ):
                    return None
                overlay_root = _TRUSTED_CONTINUITY_ROOT
            path = overlay_root / "docs/rdd-continuity-decisions.json"
            _regular(path)
            row = select_continuity_overlay(
                _load_continuity_catalog(overlay_root, expected_digest=_CONTINUITY_DIGEST), key, as_of
            )
            if row is None or row["value"] == "Unknown":
                return None
            current = conn.execute(
                "SELECT r.bundle_id, r.lock_json FROM rdd_binding b JOIN rdd_release r ON r.bundle_id=b.bundle_id "
                "WHERE b.singleton=1"
            ).fetchone()
            if current is None or tuple(current) != tuple(bound):
                return None
            return SelectedSetting(
                key,
                row["row_id"],
                bound[0],
                as_of.isoformat(),
                selector,
                unit,
                value_type,
                _setting_value(row["value"], value_type),
                row["citation"],
                row["effective_start"],
                row["effective_end"],
                row["authority_class"],
                row["source_url"],
                row["verified_snapshot_date"],
                row["extrapolation_method"],
                row["counsel_review_required_before_production"],
            )

        if local:
            return continuity()
        first = None
        if policy_schedule:
            match = re.fullmatch(r"lender\.(d[0-9]{2})\.[a-z0-9_]+", key)
            if not match or item["kind"] != "policy" or authority.get("reference") != match.group(1).upper():
                return None
            schedule = item.get("rows")
            if not isinstance(schedule, list) or not schedule:
                return None
            parsed = []
            identifiers = set()
            for row in schedule:
                start_raw, end_raw, row_id = row.get("start"), row.get("end"), row.get("id")
                if (
                    row.get("status") != "known"
                    or not isinstance(row_id, str)
                    or not row_id
                    or row_id in identifiers
                    or row.get("owner") != "fictional_lender"
                    or not isinstance(row.get("predecessor"), str)
                    or not isinstance(row.get("decisions"), list)
                    or match.group(1).upper() not in row["decisions"]
                    or not isinstance(start_raw, str)
                    or not isinstance(end_raw, str)
                ):
                    return None
                start = date.fromisoformat(start_raw)
                end = None if end_raw == "ongoing" else date.fromisoformat(end_raw)
                if start.isoformat() != start_raw or (end is not None and (end.isoformat() != end_raw or end <= start)):
                    return None
                _setting_value(row.get("value"), value_type)
                identifiers.add(row_id)
                parsed.append((start, end, row))
            parsed.sort(key=lambda entry: entry[0])
            if parsed[0][2]["predecessor"] != "":
                return None
            for previous, following in zip(parsed, parsed[1:], strict=False):
                if (
                    previous[1] is None
                    or following[0] < previous[1]
                    or following[2]["predecessor"] not in ("", previous[2]["id"])
                ):
                    return None
                if previous[1] <= as_of < following[0]:
                    return None
            first = parsed[0]
            if as_of < first[0]:
                current = conn.execute(
                    "SELECT r.bundle_id, r.lock_json FROM rdd_binding b JOIN rdd_release r ON r.bundle_id=b.bundle_id "
                    "WHERE b.singleton=1"
                ).fetchone()
                if current is None or tuple(current) != tuple(bound):
                    return None
                return PolicyAdoption(
                    "before_adoption",
                    key,
                    as_of.isoformat(),
                    bound[0],
                    first[2]["id"],
                    first[0].isoformat(),
                    source=authority["reference"],
                )
        value = select_setting([item], key, as_of, unit=unit)
        if value is None or (source_only and not projected):
            # Invalid window markers are not evidence of a missing applicable row.
            if any(
                r.get("start") in (None, "", "unknown") or r.get("end") in (None, "", "unknown") for r in item["rows"]
            ):
                return None
            identifiers = set()
            windows = []
            for candidate in item["rows"]:
                identifier = candidate["id"]
                if not isinstance(identifier, str) or not identifier or identifier in identifiers:
                    return None
                identifiers.add(identifier)
                start = date.fromisoformat(candidate["start"])
                end = None if candidate["end"] == "ongoing" else date.fromisoformat(candidate["end"])
                if start.isoformat() != candidate["start"] or (end is not None and end.isoformat() != candidate["end"]):
                    return None
                if candidate["status"] == "known":
                    _setting_value(candidate["value"], value_type)
                elif candidate["status"] != "unknown" or candidate.get("value") is not None:
                    return None
                windows.append((start, end))
            windows.sort(key=lambda window: window[0])
            if any(a[1] is None or b[0] < a[1] for a, b in zip(windows, windows[1:], strict=False)):
                return None
            if _retention_expired_proof:
                expected = [
                    {
                        "record_type": "credit_review_file",
                        "native_runs_from": "final_disposition",
                        "period_parameter": "retention_policy_years_after_payoff",
                        "runtime_anchor": "committee_decision_made",
                    },
                    {
                        "record_type": "appraisal_exemption",
                        "native_runs_from": "payoff",
                        "period_parameter": "retention_policy_years_after_payoff",
                        "runtime_anchor": "loan_ownership_ended",
                    },
                    {
                        "record_type": "origination_snapshot",
                        "native_runs_from": "payoff",
                        "period_parameter": "retention_policy_years_after_payoff",
                        "runtime_anchor": "loan_ownership_ended",
                    },
                ]
                if (
                    key != "policy.native.retention_class_anchors"
                    or policy_schedule
                    or source_only
                    or local
                    or (lock["bundle_id"] == _CONTINUITY_BUNDLE and lock["foundation_revision"] == _CONTINUITY_REVISION)
                    or len(item["rows"]) != 1
                    or len(windows) != 1
                    or windows[0][1] is None
                    or windows[0][1] <= windows[0][0]
                    or windows[0][1] > as_of
                    or item["rows"][0].get("id") != "native-retention-classes-snapshot"
                    or item["rows"][0].get("start") != "2026-12-13"
                    or item["rows"][0].get("end") != "2026-12-14"
                    or item["rows"][0].get("status") != "known"
                    or item["rows"][0].get("value") != expected
                ):
                    return None
                current = conn.execute(
                    "SELECT r.bundle_id, r.lock_json FROM rdd_binding b JOIN rdd_release r ON r.bundle_id=b.bundle_id "
                    "WHERE b.singleton=1"
                ).fetchone()
                return True if current is not None and tuple(current) == tuple(bound) else None
            return continuity()
        rows = [
            r
            for r in item["rows"]
            if r["start"] <= as_of.isoformat() and (r["end"] == "ongoing" or as_of.isoformat() < r["end"])
        ]
        if len(rows) != 1 or not isinstance(rows[0]["id"], str) or not rows[0]["id"]:
            return None
        row = rows[0]
        current = conn.execute(
            "SELECT r.bundle_id, r.lock_json FROM rdd_binding b JOIN rdd_release r ON r.bundle_id=b.bundle_id "
            "WHERE b.singleton=1"
        ).fetchone()
        if current is None or tuple(current) != tuple(bound):
            return None
        selected = SelectedSetting(
            key,
            row["id"],
            bound[0],
            as_of.isoformat(),
            selector,
            unit,
            value_type,
            copy.deepcopy(_setting_value(value, value_type)),
            authority["reference"],
            row["start"],
            row["end"],
        )
        if policy_schedule:
            return PolicyAdoption(
                "active",
                key,
                as_of.isoformat(),
                bound[0],
                first[2]["id"],
                first[0].isoformat(),
                selected,
                authority["reference"],
            )
        return selected
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError, AttributeError):
        return None


def read_los_setting(
    conn: sqlite3.Connection,
    key: str,
    as_of: date,
    *,
    unit: str,
    selector: str,
    value_type: str,
    root: Path | None = None,
) -> SelectedSetting | None:
    """Select one matched LOS release row."""
    return _read_los_setting(conn, key, as_of, unit=unit, selector=selector, value_type=value_type, root=root)


def read_los_policy_adoption(
    conn: sqlite3.Connection,
    key: str,
    as_of: date,
    *,
    unit: str,
    selector: str,
    value_type: str,
    root: Path | None = None,
) -> PolicyAdoption:
    """Distinguish a proved pre-adoption date from unknown or unsupported evidence."""
    result = _read_los_setting(
        conn, key, as_of, unit=unit, selector=selector, value_type=value_type, root=root, policy_schedule=True
    )
    return result if isinstance(result, PolicyAdoption) else PolicyAdoption("review")


def install_release(root: Path, bundle: Path, expected_revision: str, expected_lock_sha256: str) -> None:
    """Stage and verify the selected release, then publish with exception rollback."""
    root, bundle = Path(root), Path(bundle)
    if (
        not bundle.is_absolute()
        or not _REVISION.fullmatch(expected_revision)
        or not _HEX.fullmatch(expected_lock_sha256)
    ):
        raise ValueError("absolute bundle path and trusted revision and lock digest are required")
    if root.is_symlink() or not root.is_dir():
        raise ValueError("unsafe destination root")
    lock_path, payload = root / "suite.lock.json", root / "suite_data"
    # mkdir gives concurrent installers a single exclusive, recoverable workspace.
    work = root / ".rdd-install-pending"
    work.mkdir(mode=0o700)
    backup = work / "backup"
    staged = work / "staged"
    publishing = False
    existing = (False, False)
    try:
        existing = (lock_path.exists() or lock_path.is_symlink(), payload.exists() or payload.is_symlink())
        if existing[0] != existing[1]:
            raise ValueError("incomplete installed release; restore the saved pair")
        if existing[0]:
            verify_release(root)
        verify_release(
            bundle, expected_revision=expected_revision, expected_lock_sha256=expected_lock_sha256, strict_root=True
        )
        if existing[0] and _sha(lock_path.read_bytes()) == expected_lock_sha256:
            shutil.rmtree(work)
            return
        shutil.copytree(bundle, staged, symlinks=True)
        verify_release(
            staged, expected_revision=expected_revision, expected_lock_sha256=expected_lock_sha256, strict_root=True
        )
        if existing[0]:
            backup.mkdir()
            # Copies keep the old pair available throughout staging.
            shutil.copy2(lock_path, backup / "suite.lock.json")
            shutil.copytree(payload, backup / "suite_data", symlinks=True)
            verify_release(backup, strict_root=True)
        (work / "publishing").write_bytes(b"1\n")
        publishing = True
        if not existing[0]:
            os.replace(staged / "suite_data", payload)
        if existing[0]:
            os.replace(payload, work / "old-data")
            os.replace(staged / "suite_data", payload)
        os.replace(staged / "suite.lock.json", lock_path)
        verify_release(
            root, expected_revision=expected_revision, expected_lock_sha256=expected_lock_sha256, _publishing=True
        )
    except BaseException:
        if publishing and existing[0]:
            if payload.exists():
                shutil.rmtree(payload)
            shutil.copytree(backup / "suite_data", payload)
            shutil.copy2(backup / "suite.lock.json", lock_path)
        elif publishing:
            if payload.exists():
                shutil.rmtree(payload)
            lock_path.unlink(missing_ok=True)
        shutil.rmtree(work)
        raise
    shutil.rmtree(work)


def verified_expired_retention_anchor_snapshot(conn: sqlite3.Connection, as_of: date) -> bool:
    """Prove only the exact expired known snapshot under a non-overlay binding."""
    return (
        _read_los_setting(
            conn,
            "policy.native.retention_class_anchors",
            as_of,
            unit="none",
            selector="recorded_date",
            value_type="table",
            _retention_expired_proof=True,
        )
        is True
    )
