"""Exercise the offline release boundary with small synthetic bundles."""

import json
import os
from pathlib import Path

import pytest

from los import suite_data


@pytest.fixture(autouse=True)
def synthetic_schema(monkeypatch):
    monkeypatch.setattr(suite_data, "SUPPORTED_SCHEMA_SHA256", frozenset({suite_data._sha(b"{}")}))


def bundle(root: Path, revision: str = "a" * 40, value: bytes = b"first") -> tuple[str, str]:
    payload = root / "suite_data"
    payload.mkdir(parents=True)
    values = {"config/lending.yaml": value, "authorities/index.json": b"{}", "schemas/lending.schema.json": b"{}"}
    entries = []
    for name, data in sorted(values.items()):
        path = payload / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        entries.append({"path": name, "bytes": len(data), "sha256": suite_data._sha(data)})
    core = {
        "format_version": "1",
        "contract_version": "1.0",
        "foundation_revision": revision,
        "native_pins": {},
        "files": entries,
    }
    identity = suite_data._sha(suite_data._canonical(core))
    manifest = suite_data._canonical({"core": core, "bundle_id": identity})
    (payload / "manifest.json").write_bytes(manifest)
    lock = {
        "format_version": "1",
        "contract_version": "1.0",
        "foundation_revision": revision,
        "bundle_id": identity,
        "manifest_sha256": suite_data._sha(manifest),
        "config_sha256": suite_data._sha(values["config/lending.yaml"]),
        "authority_sha256": suite_data._sha(values["authorities/index.json"]),
        "schema_sha256": suite_data._sha(values["schemas/lending.schema.json"]),
    }
    lock_bytes = suite_data._canonical(lock)
    (root / "suite.lock.json").write_bytes(lock_bytes)
    return revision, suite_data._sha(lock_bytes)


def test_install_idempotence_and_previous_release(tmp_path):
    old, new, target = tmp_path / "old", tmp_path / "new", tmp_path / "target"
    old_pin = bundle(old)
    new_pin = bundle(new, "b" * 40, b"second")
    target.mkdir()
    for source, pin in ((old, old_pin), (old, old_pin), (new, new_pin), (old, old_pin)):
        suite_data.install_release(target, source, *pin)
        assert suite_data.verify_release(target)["foundation_revision"] == pin[0]
        assert (target / "suite.lock.json").read_bytes() == (source / "suite.lock.json").read_bytes()


def test_v11_and_unknown_contract_install(tmp_path):
    source, target = tmp_path / "source", tmp_path / "target"
    revision, _ = bundle(source)
    target.mkdir()
    manifest_path = source / "suite_data/manifest.json"
    lock_path = source / "suite.lock.json"
    manifest = json.loads(manifest_path.read_bytes())
    lock = json.loads(lock_path.read_bytes())
    for version in ("1.1", "2.0"):
        manifest["core"]["contract_version"] = version
        manifest["bundle_id"] = suite_data._sha(suite_data._canonical(manifest["core"]))
        raw = suite_data._canonical(manifest)
        manifest_path.write_bytes(raw)
        lock.update(contract_version=version, bundle_id=manifest["bundle_id"], manifest_sha256=suite_data._sha(raw))
        raw_lock = suite_data._canonical(lock)
        lock_path.write_bytes(raw_lock)
        if version == "1.1":
            suite_data.install_release(target, source, revision, suite_data._sha(raw_lock))
            assert suite_data.verify_release(target)["contract_version"] == version
        else:
            with pytest.raises(ValueError):
                suite_data.install_release(target, source, revision, suite_data._sha(raw_lock))
            assert suite_data.verify_release(target)["contract_version"] == "1.1"


def test_idempotent_install_does_not_replace_files(tmp_path, monkeypatch):
    source, target = tmp_path / "source", tmp_path / "target"
    pin = bundle(source)
    target.mkdir()
    suite_data.install_release(target, source, *pin)

    def no_copy(*args, **kwargs):
        raise AssertionError("idempotent install must not copy")

    monkeypatch.setattr(suite_data.shutil, "copytree", no_copy)
    suite_data.install_release(target, source, *pin)


def test_rejects_bad_inputs_without_changing_installed_pair(tmp_path):
    source, target = tmp_path / "source", tmp_path / "target"
    pin = bundle(source)
    target.mkdir()
    suite_data.install_release(target, source, *pin)
    original = (target / "suite.lock.json").read_bytes()
    with pytest.raises(ValueError):
        suite_data.install_release(target, source, pin[0], "0" * 64)
    (source / "suite_data/config/lending.yaml").write_bytes(b"tampered")
    with pytest.raises(ValueError):
        suite_data.install_release(target, source, *pin)
    assert (target / "suite.lock.json").read_bytes() == original
    assert suite_data.verify_release(target)["foundation_revision"] == pin[0]


def test_extra_files_and_symlinks_are_rejected(tmp_path):
    source = tmp_path / "source"
    bundle(source)
    extra = source / "suite_data/extra"
    extra.write_text("unexpected")
    with pytest.raises(ValueError):
        suite_data.verify_release(source)
    extra.unlink()
    extra.symlink_to("config/lending.yaml")
    with pytest.raises(ValueError):
        suite_data.verify_release(source)


def test_dirty_destination_and_interrupted_marker_fail_closed(tmp_path):
    source, target = tmp_path / "source", tmp_path / "target"
    pin = bundle(source)
    bundle(target)
    (target / "suite_data/config/lending.yaml").write_bytes(b"changed")
    with pytest.raises(ValueError):
        suite_data.install_release(target, source, *pin)
    (target / ".rdd-install-pending").mkdir()
    (target / ".rdd-install-pending/publishing").write_text("1\n")
    with pytest.raises(ValueError, match="interrupted"):
        suite_data.verify_release(target)


def test_publication_exception_rolls_back(tmp_path, monkeypatch):
    old, new, target = tmp_path / "old", tmp_path / "new", tmp_path / "target"
    old_pin = bundle(old)
    new_pin = bundle(new, "b" * 40, b"second")
    target.mkdir()
    suite_data.install_release(target, old, *old_pin)
    replace = os.replace

    def fail_lock(source, destination):
        if Path(source).name == "suite.lock.json":
            raise OSError("simulated interruption")
        replace(source, destination)

    monkeypatch.setattr(suite_data.os, "replace", fail_lock)
    with pytest.raises(OSError, match="simulated"):
        suite_data.install_release(target, new, *new_pin)
    assert suite_data.verify_release(target)["foundation_revision"] == old_pin[0]


def test_interrupted_staging_keeps_previous_release_usable(tmp_path, monkeypatch):
    old, new, target = tmp_path / "old", tmp_path / "new", tmp_path / "target"
    old_pin = bundle(old)
    new_pin = bundle(new, "b" * 40, b"second")
    target.mkdir()
    suite_data.install_release(target, old, *old_pin)
    copytree = suite_data.shutil.copytree

    def fail_staging(source, destination, **kwargs):
        if Path(destination).name == "staged":
            assert suite_data.verify_release(target)["foundation_revision"] == old_pin[0]
            raise OSError("staging interrupted")
        return copytree(source, destination, **kwargs)

    monkeypatch.setattr(suite_data.shutil, "copytree", fail_staging)
    with pytest.raises(OSError, match="staging interrupted"):
        suite_data.install_release(target, new, *new_pin)
    assert suite_data.verify_release(target)["foundation_revision"] == old_pin[0]


def test_failed_rollback_preserves_verified_backup(tmp_path, monkeypatch):
    old, new, target = tmp_path / "old", tmp_path / "new", tmp_path / "target"
    old_pin = bundle(old)
    new_pin = bundle(new, "b" * 40, b"second")
    target.mkdir()
    suite_data.install_release(target, old, *old_pin)
    replace, copytree = os.replace, suite_data.shutil.copytree

    def fail_lock(source, destination):
        if Path(source).name == "suite.lock.json":
            raise OSError("publication failed")
        replace(source, destination)

    def fail_restore(source, destination, *args, **kwargs):
        if Path(source).parent.name == "backup":
            raise OSError("restore failed")
        return copytree(source, destination, *args, **kwargs)

    monkeypatch.setattr(suite_data.os, "replace", fail_lock)
    monkeypatch.setattr(suite_data.shutil, "copytree", fail_restore)
    with pytest.raises(OSError, match="restore failed"):
        suite_data.install_release(target, new, *new_pin)
    backup = target / ".rdd-install-pending/backup"
    assert suite_data.verify_release(backup, strict_root=True)["foundation_revision"] == old_pin[0]
    with pytest.raises(ValueError, match="interrupted"):
        suite_data.verify_release(target)


def test_unsupported_version_is_rejected(tmp_path):
    source = tmp_path / "source"
    bundle(source)
    lock_path = source / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock["contract_version"] = "2.0"
    lock_path.write_bytes(suite_data._canonical(lock))
    with pytest.raises(ValueError, match="unsupported"):
        suite_data.verify_release(source)


def test_unsupported_schema_is_rejected(tmp_path, monkeypatch):
    source = tmp_path / "source"
    bundle(source)
    monkeypatch.setattr(suite_data, "SUPPORTED_SCHEMA_SHA256", frozenset())
    with pytest.raises(ValueError, match="unsupported lending schema"):
        suite_data.verify_release(source)


def test_rejects_unsafe_manifest_path_and_noncanonical_lock(tmp_path):
    source = tmp_path / "source"
    bundle(source)
    lock_path = source / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock_path.write_text(json.dumps(lock, indent=2))
    with pytest.raises(ValueError, match="noncanonical"):
        suite_data.verify_release(source)
    with pytest.raises(ValueError):
        suite_data._name("../escape")
