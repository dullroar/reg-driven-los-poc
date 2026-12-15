from datetime import date
from pathlib import Path

import pytest

from los.calendars import (
    BD_G,
    BD_P,
    CD,
    DEADLINE,
    FCA_PART_617_CALENDAR,
    WAITING,
    Calendars,
    add_days,
    fca_part_617_calendar,
    is_business_day,
    nth_day_before,
    presumed_receipt,
    reg_b_business_days,
    stricter,
)

REFERENCE = Path(__file__).resolve().parent.parent / "data" / "reference"


@pytest.fixture(scope="module")
def cal() -> Calendars:
    return Calendars.from_reference(REFERENCE)


@pytest.mark.spec("CAL-1")
def test_at01_dates(cal):
    # Sixth element received Mon 2027-03-01: due Thu 2027-03-04 (3 business days).
    assert add_days(date(2027, 3, 1), 3, BD_G, cal) == date(2027, 3, 4)
    assert add_days(date(2027, 3, 1), 3, BD_P, cal) == date(2027, 3, 4)


@pytest.mark.spec("CAL-1", "CAL-2")
def test_at02_dates(cal):
    receipt = presumed_receipt(date(2027, 3, 4), cal)
    assert receipt == date(2027, 3, 8)  # Fri, Sat, Mon
    assert add_days(receipt, 4, BD_P, cal) == date(2027, 3, 12)
    assert nth_day_before(date(2027, 3, 12), 4, BD_P, cal) == date(2027, 3, 8)


@pytest.mark.spec("CAL-1", "CAL-2")
def test_at03_dates(cal):
    assert add_days(date(2027, 3, 9), 3, BD_P, cal) == date(2027, 3, 12)
    receipt = presumed_receipt(date(2027, 3, 9), cal)
    assert receipt == date(2027, 3, 12)
    assert add_days(receipt, 3, BD_P, cal) == date(2027, 3, 16)


@pytest.mark.spec("CAL-1")
def test_at04_dates(cal):
    assert add_days(date(2027, 3, 11), 3, BD_P, cal) == date(2027, 3, 15)


@pytest.mark.spec("CAL-1")
def test_at05_calendar_days(cal):
    assert add_days(date(2027, 3, 1), 30, CD, cal) == date(2027, 3, 31)


@pytest.mark.spec("CAL-1")
def test_zero_count_and_start_day_not_counted(cal):
    assert add_days(date(2027, 3, 1), 0, CD, cal) == date(2027, 3, 1)
    assert add_days(date(2027, 3, 1), 1, CD, cal) == date(2027, 3, 2)
    with pytest.raises(ValueError):
        add_days(date(2027, 3, 1), -1, CD, cal)


@pytest.mark.spec("CAL-1")
def test_holiday_in_window(cal):
    # Thu 2027-11-25 is Thanksgiving. 2 days after Wed 11-24 skips it.
    assert add_days(date(2027, 11, 24), 2, BD_P, cal) == date(2027, 11, 27)  # Fri 26, Sat 27
    assert add_days(date(2027, 11, 24), 2, BD_G, cal) == date(2027, 11, 29)  # Fri 26, Mon 29


@pytest.mark.spec("CAL-1")
def test_saturday_counts_in_bd_p_only(cal):
    friday = date(2027, 3, 5)
    assert add_days(friday, 1, BD_P, cal) == date(2027, 3, 6)
    assert add_days(friday, 1, BD_G, cal) == date(2027, 3, 8)
    assert not is_business_day(date(2027, 3, 7), BD_P, cal)  # Sunday


@pytest.mark.spec("CAL-1")
def test_year_end(cal):
    # Fri 2027-12-24 is the observed Christmas holiday. Mon 12-27 is a business day.
    assert add_days(date(2027, 12, 23), 1, BD_G, cal) == date(2027, 12, 27)
    assert add_days(date(2027, 12, 30), 2, BD_G, cal) == date(2028, 1, 4)  # Fri 12-31 observed, Mon 01-03, Tue 01-04


@pytest.mark.spec("CAL-1")
def test_christmas_2027_observed_friday(cal):
    friday, saturday = date(2027, 12, 24), date(2027, 12, 25)
    assert is_business_day(friday, BD_P, cal)
    assert not is_business_day(friday, BD_G, cal)
    assert not is_business_day(saturday, BD_P, cal)
    assert not is_business_day(saturday, BD_G, cal)
    assert is_business_day(friday, CD, cal)


@pytest.mark.spec("CAL-1")
def test_office_closed_blocks_bd_g_only():
    cal = Calendars(holidays={}, office_closed=frozenset({date(2027, 3, 3)}))
    assert not is_business_day(date(2027, 3, 3), BD_G, cal)
    assert is_business_day(date(2027, 3, 3), BD_P, cal)
    with pytest.raises(ValueError):
        is_business_day(date(2027, 3, 3), "XX", cal)


@pytest.mark.spec("CAL-3")
def test_stricter():
    early, late = date(2027, 3, 1), date(2027, 3, 5)
    assert stricter(early, late, DEADLINE) == early
    assert stricter(late, early, WAITING) == late
    with pytest.raises(ValueError):
        stricter(early, late, "other")


@pytest.mark.spec("CAL-3")
def test_reg_b_business_days(cal):
    friday = date(2027, 3, 5)
    assert reg_b_business_days(friday, 3, DEADLINE, cal) == date(2027, 3, 9)  # BD-P: Sat, Mon, Tue
    assert reg_b_business_days(friday, 3, WAITING, cal) == date(2027, 3, 10)  # BD-G: Mon, Tue, Wed


@pytest.mark.spec("CAL-4")
def test_fca_part_617_is_calendar_days():
    assert FCA_PART_617_CALENDAR == CD
    assert fca_part_617_calendar() == CD


@pytest.mark.parametrize("key", ["policy.native.role_catalog", "policy.native.office_closures"])
def test_unrelated_verified_release_preserves_only_unchanged_governance(rt, tmp_path, monkeypatch, key):
    from los.suite_data import read_los_setting
    from tests.review.test_d15_policy_release import bind_modified

    bundle = bind_modified(rt, tmp_path, monkeypatch, key="lender.d14.locked_amendment", action="changed")
    row = read_los_setting(rt.conn, key, rt.clock.today(), unit="none", selector="recorded_date", value_type="table")
    assert row is not None and row.bundle_id == bundle
    assert row.authority_class == "institutional_policy"
    assert (
        read_los_setting(
            rt.conn,
            "fzd.flood_escrow.small_institution_assets",
            rt.clock.today(),
            unit="USD",
            selector="event_date",
            value_type="decimal",
        )
        is None
    )
    if key.endswith("office_closures"):
        assert is_business_day(date(2027, 3, 3), BD_G, rt.calendars)
        assert is_business_day(date(2027, 3, 3), BD_P, rt.calendars)


@pytest.mark.parametrize("key", ["policy.native.role_catalog", "policy.native.office_closures"])
def test_changed_governance_contract_does_not_borrow_continuity(rt, tmp_path, monkeypatch, key):
    from los.suite_data import read_los_setting
    from tests.review.test_d15_policy_release import bind_modified

    bind_modified(rt, tmp_path, monkeypatch, key=key, action="changed")
    assert (
        read_los_setting(rt.conn, key, rt.clock.today(), unit="none", selector="recorded_date", value_type="table")
        is None
    )


def test_matched_calendar_load_is_lazy_when_projection_is_missing(rt, tmp_path, monkeypatch):
    import shutil

    import los.suite_data

    shutil.copy2(REFERENCE.parent.parent / "suite.lock.json", tmp_path / "suite.lock.json")
    shutil.copytree(REFERENCE.parent.parent / "suite_data", tmp_path / "suite_data")
    (tmp_path / "suite_data/projections/los.json").unlink()
    monkeypatch.setattr(los.suite_data, "__file__", str(tmp_path / "src/los/suite_data.py"))
    calendar = Calendars.from_reference(REFERENCE, conn=rt.conn, as_of=rt.clock.today)
    assert is_business_day(date(2027, 3, 3), BD_P, calendar)
    with pytest.raises(ValueError, match="closures are unavailable"):
        is_business_day(date(2027, 3, 3), BD_G, calendar)


@pytest.mark.parametrize("key", ["policy.native.role_catalog", "policy.native.office_closures"])
def test_explicit_unknown_governance_cannot_borrow_continuity(rt, tmp_path, monkeypatch, key):
    import json

    from los.suite_data import _canonical, _sha, read_los_setting
    from tests.review.test_d15_policy_release import bind_modified

    previous = bind_modified(rt, tmp_path, monkeypatch, key="lender.d14.locked_amendment", action="changed")
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = tmp_path / "suite_data" / name
        payload = json.loads(path.read_bytes())
        item = next(item for item in payload["settings"] if item["key"] == key)
        item["rows"][0]["status"] = "unknown"
        item["rows"][0].pop("value")
        raw = _canonical(payload)
        path.write_bytes(raw)
        entry = next(item for item in manifest["core"]["files"] if item["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release WHERE bundle_id=?", (previous,)).fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
    assert (
        read_los_setting(rt.conn, key, rt.clock.today(), unit="none", selector="recorded_date", value_type="table")
        is None
    )


def test_unavailable_role_review_is_declared_denial_without_handler(rt, monkeypatch):
    import json

    import los.operations.originators  # noqa: F401
    import los.suite_data
    from los.operations.registry import REGISTRY, call_operation

    for user, role in (("policy-compliance", "compliance"), ("policy-examiner", "examiner")):
        rt.conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (user, user, json.dumps([role])),
        )
    invoked = []
    monkeypatch.setattr(REGISTRY["originators.correct"], "handler", lambda call: invoked.append(call))
    monkeypatch.setattr(los.suite_data, "read_los_setting", lambda *args, **kwargs: None)
    allowed_candidate = call_operation(rt, "policy-compliance", "originators.correct")
    assert allowed_candidate.status == 409
    assert "locked-amendment policy" in allowed_candidate.data["error"]["message"]
    assert call_operation(rt, "policy-examiner", "originators.correct").status == 403
    assert call_operation(rt, "policy-compliance", "parameters.list").status == 403
    assert not invoked
