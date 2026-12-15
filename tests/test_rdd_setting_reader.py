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
from los.suite_data import _canonical, _sha, read_los_policy_adoption, read_los_setting

ROOT = Path(__file__).resolve().parents[1]
KEY = "lender.d02.each_borrower_courtesy"
DAY = date(2027, 3, 3)
ARGS = {"unit": "none", "selector": "event_date", "value_type": "text"}


def test_verified_v11_binding_reads_setting(rt):
    from los.suite_data import verify_release

    root = Path(os.environ.get("RDD_REVIEW_V11_BUNDLE", str(ROOT)))
    lock = verify_release(
        root,
        expected_revision=os.environ.get("RDD_REVIEW_V11_REVISION"),
        expected_lock_sha256=os.environ.get("RDD_REVIEW_V11_LOCK_SHA256"),
    )
    assert lock["contract_version"] == "1.1"

    def ensure_release():
        row = rt.conn.execute("SELECT lock_json FROM rdd_release WHERE bundle_id=?", (lock["bundle_id"],)).fetchone()
        if row is None:
            parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release LIMIT 1").fetchone()[0]
            rt.conn.execute(
                "INSERT INTO rdd_release VALUES (?, ?, ?)", (lock["bundle_id"], json.dumps(lock), parameters)
            )
            row = rt.conn.execute(
                "SELECT lock_json FROM rdd_release WHERE bundle_id=?", (lock["bundle_id"],)
            ).fetchone()
        assert json.loads(row[0]) == lock

    ensure_release()
    ensure_release()  # The immutable row may already be installed and bound.
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (lock["bundle_id"],))
    selected = read_los_setting(rt.conn, KEY, DAY, root=root, **ARGS)
    assert selected and selected.bundle_id == lock["bundle_id"]
    assert selected.row_id == "d02-each-borrower-courtesy"
    rt.conn.execute("DELETE FROM rdd_binding")
    assert read_los_setting(rt.conn, KEY, DAY, root=root, **ARGS) is None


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


def test_binding_status_separates_matched_legacy_and_orphan(rt):
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx = RuleContext(source, DAY)
    assert ctx.binding_status() == "matched"
    assert ctx.matched_release() is not None and ctx.setting(KEY, **ARGS) is not None
    assert RuleContext.for_test(as_of=DAY).binding_status() == "legacy"
    original = rt.conn.execute("SELECT bundle_id FROM rdd_binding").fetchone()[0]
    rt.conn.execute("DELETE FROM rdd_binding")
    assert ctx.binding_status() == "legacy" and ctx.setting(KEY, **ARGS) is None
    rt.conn.execute("PRAGMA foreign_keys = OFF")
    rt.conn.execute("INSERT INTO rdd_binding VALUES (1, ?)", ("a" * 64,))
    assert ctx.binding_status() == "review" and ctx.setting(KEY, **ARGS) is None
    rt.conn.execute("UPDATE rdd_binding SET bundle_id = ?", (original,))
    rt.conn.execute("PRAGMA foreign_keys = ON")
    assert ctx.binding_status() == "matched"


def test_binding_wrong_lock_and_unavailable_evidence_stay_in_review(rt, monkeypatch):
    import los.params

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx = RuleContext(source, DAY)
    original = rt.conn.execute("SELECT bundle_id,lock_json,parameters_json FROM rdd_release").fetchone()
    incorrect = json.loads(original[1])
    incorrect["foundation_revision"] = "0" * 40
    other = "b" * 64
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (other, json.dumps(incorrect), original[2]))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (other,))
    assert ctx.binding_status() == "review" and ctx.setting(KEY, **ARGS) is None
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (original[0],))
    monkeypatch.setattr(los.params, "release_evidence", lambda *args: (None, "unavailable", []))
    assert ctx.binding_status() == "review"
    assert ctx.matched_release() is None


def test_matched_lock_does_not_substitute_for_verified_setting_bytes(rt, released_copy, monkeypatch):
    import los.suite_data

    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    ctx = RuleContext(source, DAY)
    read = los.suite_data.read_los_setting
    monkeypatch.setattr(
        los.suite_data, "read_los_setting", lambda conn, key, day, **kw: read(conn, key, day, root=released_copy, **kw)
    )
    assert ctx.binding_status() == "matched" and ctx.setting(KEY, **ARGS) is not None
    path = released_copy / "suite_data/projections/los.json"
    content = path.read_bytes()
    path.write_bytes(content.replace(b"lender.d02.each_borrower_courtesy", b"lender.d02.each_borrower_courtesx", 1))
    assert ctx.binding_status() == "matched"  # This status authenticates the binding, not the payload.
    assert ctx.setting(KEY, **ARGS) is None


def test_partial_or_invalid_release_interface_cannot_fall_back():
    class Partial:
        def matched_release(self):
            return None

    class BadStatus:
        def binding_status(self):
            return "unexpected"

    assert RuleContext(Partial(), DAY).binding_status() == "review"
    assert RuleContext(BadStatus(), DAY).binding_status() == "review"


def test_policy_adoption_real_d24_boundary_and_context(rt):
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), DAY)
    key = "lender.d24.permitted_source"
    before = ctx.policy_adoption(key, as_of=date(2027, 3, 2), **ARGS)
    assert before.status == "before_adoption" and before.first_start == "2027-03-03"
    assert before.first_row_id == "d24-permitted-source" and before.bundle_id == ctx.matched_release()
    assert before.source == "D24"
    assert before.selected is None
    for day in (DAY, date(2027, 3, 4)):
        active = ctx.policy_adoption(key, as_of=day, **ARGS)
        assert active.status == "active" and active.selected.row_id == "d24-permitted-source"
        assert active.selected.value == "documented timely permitted source"
        assert active.selected.bundle_id == before.bundle_id
    assert ctx.policy_adoption(key, unit="USD", selector="event_date", value_type="text").status == "review"
    assert ctx.policy_adoption(key, unit="none", selector="rate_set_date", value_type="text").status == "review"
    assert (
        ctx.policy_adoption(
            "mla.active_duty.order_period", unit="day", selector="event_date", value_type="integer"
        ).status
        == "review"
    )
    assert RuleContext.for_test(as_of=DAY).policy_adoption(key, **ARGS).status == "review"
    rt.conn.execute("DELETE FROM rdd_binding")
    assert ctx.policy_adoption(key, **ARGS).status == "review"


def _bind_both(rt, root, config, projection):
    paths = ("config/lending.json", "projections/los.json")
    for name, obj in zip(paths, (config, projection), strict=True):
        (root / "suite_data" / name).write_bytes(_canonical(obj))
    manifest_path = root / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for entry in manifest["core"]["files"]:
        if entry["path"] in paths:
            raw = (root / "suite_data" / entry["path"]).read_bytes()
            entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = root / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))


@pytest.mark.parametrize(
    "variant",
    [
        "unknown",
        "future_unknown",
        "overlap",
        "gap",
        "gap_resume",
        "prior",
        "not_admitted",
        "wrong_consumer",
        "missing",
        "bad_type",
    ],
)
def test_policy_adoption_malformed_schedules_hold(rt, released_copy, variant):
    key = "lender.d24.permitted_source"
    config = json.loads((released_copy / "suite_data/config/lending.json").read_bytes())
    projection = json.loads((released_copy / "suite_data/projections/los.json").read_bytes())
    for obj in (config, projection):
        item = next(s for s in obj["settings"] if s["key"] == key)
        row = item["rows"][0]
        if variant == "unknown":
            row["status"] = "unknown"
            row["value"] = None
        elif variant == "future_unknown":
            row["end"] = "2028-01-01"
            item["rows"].append(
                dict(row, id="unknown-future", start="2028-01-01", end="ongoing", status="unknown", value=None)
            )
        elif variant == "overlap":
            other = dict(row, id="conflict", start="2027-03-04", end="2027-03-10")
            item["rows"].append(other)
        elif variant in ("gap", "gap_resume"):
            row["end"] = "2027-03-04"
            other = dict(row, id="later", start="2027-03-06", end="ongoing", predecessor=row["id"])
            item["rows"].append(other)
        elif variant == "prior":
            row["predecessor"] = "unavailable-prior-row"
        elif variant == "not_admitted" and obj is config:
            item["consumers"] = ["compliance"]
        elif variant == "wrong_consumer" and obj is projection:
            obj["consumer"] = "compliance"
        elif variant == "missing":
            item["rows"] = []
        elif variant == "bad_type":
            row["value"] = 1
    _bind_both(rt, released_copy, config, projection)
    day = date(2027, 3, 5) if variant == "gap" else date(2027, 3, 6) if variant == "gap_resume" else date(2027, 3, 2)
    result = read_los_policy_adoption(rt.conn, key, day, root=released_copy, **ARGS)
    if variant == "gap_resume":
        assert result.status == "active" and result.selected.row_id == "later"
        assert result.selected.start == "2027-03-06"
    else:
        assert result.status == "review" and result.selected is None


@pytest.mark.parametrize("name", ["config/lending.json", "projections/los.json", "manifest.json"])
def test_policy_adoption_same_size_tamper_holds(rt, released_copy, name):
    key = "lender.d24.permitted_source"
    day = date(2027, 3, 2)
    assert read_los_policy_adoption(rt.conn, key, day, root=released_copy, **ARGS).status == "before_adoption"
    path = released_copy / "suite_data" / name
    stat = path.stat()
    data = path.read_bytes()
    needle = b"lender.d24.permitted_source" if name != "manifest.json" else b"los.json"
    index = data.index(needle)
    path.write_bytes(data[:index] + bytes([data[index] ^ 1]) + data[index + 1 :])
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert path.stat().st_size == stat.st_size
    assert read_los_policy_adoption(rt.conn, key, day, root=released_copy, **ARGS).status == "review"


@pytest.mark.parametrize("day", [date(2027, 3, 1), date(2027, 3, 3)])
@pytest.mark.parametrize(
    ("key", "selector", "unit", "value_type"),
    [
        ("llim.borrower.maximum_fraction", "event_date", "percent", "decimal"),
        ("fzd.coverage_minimum", "event_date", "none", "object"),
        ("respa.lender.annual_volume", "event_date", "USD", "decimal"),
        ("mla.active_duty.order_period", "event_date", "day", "integer"),
        ("hpml.rate_spread_thresholds", "rate_set_date", "none", "object"),
        ("atr.repayment.income_assets_evidence", "event_date", "none", "object"),
        ("ecoa.action_notice_timing", "event_date", "none", "object"),
        ("ecoa.valuation_copy_requirements", "event_date", "none", "object"),
        ("atr.qm.annual_amounts", "consummation_date", "none", "object"),
    ],
)
def test_continuity_reads_regimes(rt, day, key, selector, unit, value_type):
    result = read_los_setting(rt.conn, key, day, root=ROOT, selector=selector, unit=unit, value_type=value_type)
    assert result is not None
    assert result.authority_class and result.source_url and result.extrapolation_method
    assert result.counsel_review_required_before_production is True


def test_continuity_boundaries_and_local_inputs(rt, released_copy):
    overlay = released_copy / "docs/rdd-continuity-decisions.json"
    overlay.parent.mkdir()
    shutil.copy2(ROOT / "docs/rdd-continuity-decisions.json", overlay)
    annual = dict(unit="USD", selector="consummation_date", value_type="decimal")
    key = "atr.qm.small_creditor.asset_threshold"
    historical = read_los_setting(rt.conn, key, date(2026, 1, 7), root=released_copy, **annual)
    assert historical.value == Decimal("2785000000") and historical.authority_class is None
    future = read_los_setting(rt.conn, key, DAY, root=released_copy, **annual)
    assert future and future.authority_class == "cpi_extrapolation"
    for local, selector in [
        ("hpml.apor.synthetic_schedule", "rate_set_date"),
        ("atr.qm.small_creditor.asset_threshold.grace", "consummation_date"),
    ]:
        row = read_los_setting(
            rt.conn, local, DAY, root=released_copy, unit="none", selector=selector, value_type="object"
        )
        assert row and row.source_url and row.value
        if local.startswith("hpml"):
            assert row.value["synthetic_extrapolated"] is True
        else:
            assert row.value["application_before"] == "2027-04-01"
    assert (
        read_los_setting(
            rt.conn,
            "respa.referral_records.retention",
            DAY,
            root=released_copy,
            unit="year",
            selector="event_date",
            value_type="integer",
        )
        is None
    )
    overlay.write_bytes(overlay.read_bytes() + b" ")
    assert read_los_setting(rt.conn, key, DAY, root=released_copy, **annual) is None
    overlay.unlink()
    assert read_los_setting(rt.conn, key, DAY, root=released_copy, **annual) is None


def test_source_only_requires_overlay_and_exact_bundle(rt, released_copy):
    overlay = released_copy / "docs/rdd-continuity-decisions.json"
    overlay.parent.mkdir()
    shutil.copy2(ROOT / "docs/rdd-continuity-decisions.json", overlay)
    key = "atr.qm.annual_amounts"
    args = dict(unit="none", selector="consummation_date", value_type="object")
    assert read_los_setting(rt.conn, key, DAY, root=released_copy, **args)
    assert read_los_setting(rt.conn, key, date(2025, 1, 1), root=released_copy, **args) is None
    config = json.loads((released_copy / "suite_data/config/lending.json").read_bytes())
    projection = json.loads((released_copy / "suite_data/projections/los.json").read_bytes())
    projection["extra"] = "different bundle"
    _bind_both(rt, released_copy, config, projection)
    assert read_los_setting(rt.conn, key, DAY, root=released_copy, **args) is None


def test_unknown_demo_identity_does_not_become_fact(rt):
    catalog = json.loads((ROOT / "docs/rdd-continuity-decisions.json").read_text())
    config = json.loads((ROOT / "suite_data/config/lending.json").read_text())["settings"]
    projection = json.loads((ROOT / "suite_data/projections/los.json").read_text())["settings"]
    admitted = {s["key"] for s in projection}
    for row in catalog:
        if row["value"] != "Unknown" or row["key"] not in admitted:
            continue
        item = next(s for s in config if s["key"] == row["key"])
        selected = read_los_setting(
            rt.conn, row["key"], DAY, root=ROOT, unit=item["unit"], selector=item["selector"], value_type=item["type"]
        )
        assert selected is None or selected.authority_class is None


@pytest.mark.parametrize(
    ("key", "selector", "unit", "value_type", "start", "snapshot", "value"),
    [
        (
            "ybs.fca.small_income_guidance",
            "origination_date",
            "none",
            "object",
            date(2024, 1, 1),
            date(2024, 1, 1),
            {
                "accrual_fallback": "when cash basis information is unavailable",
                "amount_usd": "350000",
                "measure": "gross_cash_farm_income",
                "operator": "lt",
            },
        ),
        (
            "hvcre.fca.implementation_guidance",
            "origination_date",
            "none",
            "object",
            date(2026, 1, 1),
            date(2026, 1, 1),
            {
                "implementation_date": "2026-01-01",
                "material_change": "reevaluate as new exposure when conditions in footnote 1 apply",
                "prior_loans": "not subject to HVCRE risk weight",
            },
        ),
        (
            "trid.presumed_receipt.after_mailing",
            "event_date",
            "business_day",
            "integer",
            date(2026, 12, 10),
            date(2026, 12, 10),
            3,
        ),
    ],
)
def test_guidance_continuity_and_pinned_precedence(rt, key, selector, unit, value_type, start, snapshot, value):
    from datetime import timedelta

    args = dict(root=ROOT, selector=selector, unit=unit, value_type=value_type)
    assert read_los_setting(rt.conn, key, start - timedelta(days=1), **args) is None
    original = read_los_setting(rt.conn, key, snapshot, **args)
    assert original is not None and original.value == value and original.authority_class is None
    for day in (date(2027, 3, 1), date(2027, 3, 3)):
        selected = read_los_setting(rt.conn, key, day, **args)
        assert selected is not None and selected.value == value
        assert selected.authority_class == "regulatory_alignment_policy"
        assert selected.source and selected.source_url and selected.verified_snapshot_date
        assert selected.extrapolation_method and selected.counsel_review_required_before_production is True
        assert read_los_setting(rt.conn, key, day, root=ROOT, selector=selector, unit=unit, value_type="text") is None


def test_unknown_value_omission_allows_typed_continuity(rt):
    cases = (
        ("policy.native.chartered_territory", "effective_date", "table"),
        ("policy.native.hpml_small_creditor_escrow_exempt", "consummation_date", "boolean"),
        ("policy.native.flood_escrow_lender_profile", "effective_date", "text"),
    )
    selected = [
        read_los_setting(rt.conn, key, DAY, root=ROOT, unit="none", selector=selector, value_type=kind)
        for key, selector, kind in cases
    ]
    assert all(row is not None for row in selected)
    assert any(row["county_fips"] == "19153" for row in selected[0].value)
    assert selected[1].value is False
    profile = json.loads(selected[2].value)
    assert profile["small_lender_escrow_exempt"] is False
    assert profile["total_assets_usd"] == "2450000000"
    assert (
        read_los_setting(
            rt.conn,
            "policy.native.lending_limit_base",
            date(2027, 8, 1),
            root=ROOT,
            unit="USD",
            selector="event_date",
            value_type="decimal",
        )
        is None
    )


def test_cev_income_threshold_local_admission_is_typed_and_pin_bound(rt, released_copy):
    key = "cev.fca.income_capacity_threshold"
    args = dict(selector="event_date", unit="USD", value_type="decimal")
    day = date(2027, 3, 3)
    result = read_los_setting(rt.conn, key, day, root=ROOT, **args)
    assert result is not None and result.value == Decimal("250000")
    assert result.row_id == "continuity-cev-income-capacity-snapshot"
    assert read_los_setting(rt.conn, key, day, root=ROOT, **{**args, "unit": "none"}) is None
    assert read_los_setting(rt.conn, key, day, root=released_copy, **args) is None


def test_cev_synthetic_board_adoption_is_dated_and_pin_bound(rt, released_copy):
    key = "policy.native.cev_board_adoption"
    args = dict(selector="event_date", unit="none", value_type="object")
    assert read_los_setting(rt.conn, key, date(2025, 12, 31), root=ROOT, **args) is None
    selected = read_los_setting(rt.conn, key, date(2027, 3, 3), root=ROOT, **args)
    assert selected is not None
    assert selected.value == {"record_id": "BRD-2026-CEV-01", "synthetic_demo_profile": True}
    assert selected.authority_class == "synthetic_demo_profile"
    assert selected.source_url and selected.counsel_review_required_before_production is True
    assert read_los_setting(rt.conn, key, date(2027, 3, 3), root=released_copy, **args) is None
    assert read_los_setting(rt.conn, key, date(2027, 3, 3), root=ROOT, **{**args, "value_type": "text"}) is None


def test_hvcre_rule_effective_and_fca_implementation_dates_remain_distinct(rt):
    rule = read_los_setting(
        rt.conn,
        "hvcre.exposure.risk_weight",
        date(2025, 1, 1),
        root=ROOT,
        selector="event_date",
        unit="percent",
        value_type="decimal",
    )
    guidance = read_los_setting(
        rt.conn,
        "hvcre.fca.implementation_guidance",
        date(2026, 1, 1),
        root=ROOT,
        selector="origination_date",
        unit="none",
        value_type="object",
    )
    assert rule is not None and rule.value == Decimal("150") and rule.row_id == "hvcre-risk-weight-effective-day"
    assert guidance is not None and guidance.value["implementation_date"] == "2026-01-01"
    assert guidance.row_id == "hvcre-fca-guidance-2026"
