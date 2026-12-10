"""Unrelated applications do not need the RESPA act and lifecycle scans."""

import pytest

from los.deadlines import respa_counseling, respa_referral_projection, respa_x_projection


@pytest.mark.parametrize(
    ("module", "function", "expected"),
    [
        (respa_counseling, "sync_counseling", "respa_counseling_information_received"),
        (respa_x_projection, "sync", "respa_x_documentary_occurrence"),
        (respa_referral_projection, "sync_referrals", "respa_referral_attested"),
    ],
)
def test_respa_empty_occurrence_does_not_scan_unrelated_acts(seeded_rt, monkeypatch, module, function, expected):
    calls = []

    def events(rt, app, event_type):
        calls.append(event_type)
        return []

    monkeypatch.setattr(module, "events_of", events)
    if hasattr(module, "lifecycle"):

        def unexpected_lifecycle(*_args):
            raise AssertionError("empty occurrence must not scan lifecycle")

        monkeypatch.setattr(module, "lifecycle", unexpected_lifecycle)
    getattr(module, function)(seeded_rt, "s01-app-1", seeded_rt.clock.now().isoformat())
    assert calls == [expected]
