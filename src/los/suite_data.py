"""Verify and install a locally supplied Foundation release.

Installation uses a private staging directory on the destination filesystem.
If publication is interrupted, a .rdd-install-* directory may retain the old
pair. Restore both files from its backup directory before using the release.
The checker never repairs an interrupted install.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
from pathlib import Path, PurePosixPath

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
        or lock["contract_version"] != "1.0"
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
