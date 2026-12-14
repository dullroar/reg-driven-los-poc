"""The matched database binding is the authority for a typed LOS setting."""

import json
import os
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.suite_data import _canonical, _sha, read_los_setting

ROOT = Path(__file__).resolve().parents[1]
KEY = "lender.d02.each_borrower_courtesy"
DAY = date(2027, 3, 3)
ARGS = {"unit": "none", "selector": "event_date", "value_type": "text"}


@pytest.fixture
def released_copy(tmp_path):
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        dest = tmp_path / "suite_data" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, dest)
    return tmp_path


def test_real_bound_source_returns_typed_row_and_provenance(rt):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx = RuleContext(source, DAY)
    selected = ctx.setting(KEY, **ARGS)
    assert selected is not None
    assert selected.value == "each borrower by closing including TILA courtesy"
    assert selected.key == KEY and selected.row_id == "d02-each-borrower-courtesy"
    assert selected.bundle_id == source.matched_release()
    assert selected.as_of == "2027-03-03" and selected.source == "D02"
    assert ctx.setting_reads == [selected]
    assert ctx.dated(DAY).setting(KEY, **ARGS) == selected
    assert ctx.setting_reads == [selected, selected]
    value = ctx.setting(
        "lender.d17.dti_tolerance", unit="percentage_point", selector="event_date", value_type="decimal"
    )
    assert value is not None and value.value == Decimal("0.05")
    score = ctx.setting(
        "policy.native.credit_bureau_score_max", unit="count", selector="effective_date", value_type="integer"
    )
    assert score is not None and score.value == 850 and score.start == "2025-01-01"
    flag = ctx.setting(
        "policy.native.flood_cap_at_insurable_value", unit="none", selector="effective_date", value_type="boolean"
    )
    assert flag is not None and flag.value is True and flag.start == "2026-01-01"


def test_date_type_scope_and_absent_binding_fail_closed(rt, released_copy):
    def read(key=KEY, day=DAY, **overrides):
        return read_los_setting(rt.conn, key, day, root=released_copy, **{**ARGS, **overrides})

    assert read() is not None
    assert read(day=date(2027, 3, 2)) is None
    assert read(unit="USD") is None
    assert read(selector="rate_set_date") is None
    assert read(value_type="integer") is None
    assert read(key="missing.setting") is None
    assert read(key="atr.qm.annual_amounts", selector="consummation_date", value_type="object") is None
    assert (
        read(
            key="atr.qm.small_creditor.asset_threshold",
            day=date(2027, 1, 1),
            unit="USD",
            selector="consummation_date",
            value_type="decimal",
        )
        is None
    )
    annual = {"unit": "USD", "selector": "consummation_date", "value_type": "decimal"}
    assert (
        read_los_setting(
            rt.conn, "atr.qm.small_creditor.asset_threshold", date(2026, 1, 6), root=released_copy, **annual
        )
        is None
    )
    assert read_los_setting(
        rt.conn, "atr.qm.small_creditor.asset_threshold", date(2026, 1, 7), root=released_copy, **annual
    ).value == Decimal("2785000000")
    assert read_los_setting(
        rt.conn, "atr.qm.small_creditor.asset_threshold", date(2026, 12, 31), root=released_copy, **annual
    ).value == Decimal("2785000000")
    rt.conn.execute("DELETE FROM rdd_binding")
    assert read() is None
    assert RuleContext.for_test(as_of=DAY).setting(KEY, **ARGS) is None


@pytest.mark.parametrize("name", ["projections/los.json", "config/lending.json", "manifest.json"])
def test_same_length_preserved_metadata_tampering_is_detected(rt, released_copy, name):
    assert read_los_setting(rt.conn, KEY, DAY, root=released_copy, **ARGS) is not None
    path = released_copy / "suite_data" / name
    stat = path.stat()
    raw = path.read_bytes()
    pos = raw.index(b"lender.d02.each_borrower_courtesy") if name != "manifest.json" else raw.index(b"los.json")
    path.write_bytes(raw[:pos] + bytes([raw[pos] ^ 1]) + raw[pos + 1 :])
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert path.stat().st_size == stat.st_size and path.stat().st_mtime_ns == stat.st_mtime_ns
    assert read_los_setting(rt.conn, KEY, DAY, root=released_copy, **ARGS) is None


def test_binding_change_is_not_cached(rt, released_copy):
    assert read_los_setting(rt.conn, KEY, DAY, root=released_copy, **ARGS) is not None
    other = "a" * 64
    original = rt.conn.execute("SELECT bundle_id,lock_json,parameters_json FROM rdd_release").fetchone()
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (other, original[1], original[2]))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (other,))
    assert read_los_setting(rt.conn, KEY, DAY, root=released_copy, **ARGS) is None
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (original[0],))
    assert read_los_setting(rt.conn, KEY, DAY, root=released_copy, **ARGS) is not None


def _bind_projection(rt, released_copy, projection):
    projection_path = released_copy / "suite_data/projections/los.json"
    raw = _canonical(projection)
    projection_path.write_bytes(raw)
    manifest_path = released_copy / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    entry = next(x for x in manifest["core"]["files"] if x["path"] == "projections/los.json")
    entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    manifest_bytes = _canonical(manifest)
    manifest_path.write_bytes(manifest_bytes)
    lock_path = released_copy / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(manifest_bytes))
    lock_path.write_bytes(_canonical(lock))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))


def test_wrong_consumer_projection_even_with_matching_synthetic_binding(rt, released_copy):
    projection_path = released_copy / "suite_data/projections/los.json"
    projection = json.loads(projection_path.read_bytes())
    projection["consumer"] = "compliance"
    _bind_projection(rt, released_copy, projection)
    assert read_los_setting(rt.conn, KEY, DAY, root=released_copy, **ARGS) is None


def test_config_does_not_admit_compliance_only_key_even_if_projection_claims_it(rt, released_copy):
    projection = json.loads((released_copy / "suite_data/projections/los.json").read_bytes())
    config = json.loads((released_copy / "suite_data/config/lending.json").read_bytes())
    item = next(x for x in config["settings"] if x["key"] == "respa.lender.annual_volume")
    projection["settings"].append(item)
    _bind_projection(rt, released_copy, projection)
    assert (
        read_los_setting(
            rt.conn,
            item["key"],
            date(2026, 12, 7),
            root=released_copy,
            unit="USD",
            selector="event_date",
            value_type="decimal",
        )
        is None
    )
