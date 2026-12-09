"""Institution transmittal data follows the reporting year and keeps missing values missing."""

from types import SimpleNamespace

from los.reports.hmda_transmittal import profile


class Parameters:
    def __init__(self):
        self.calls = []

    def get(self, name, as_of):
        self.calls.append((name, as_of))
        if name == "institution_name":
            return ("Prior institution" if as_of == "2026-12-31" else "Later institution", 1)
        if name == "hmda_contact_name":
            return ("Unknown", 2)
        return None


def test_hmda_transmittal_uses_reporting_year_and_omits_unrecorded_data():
    params = Parameters()
    rt = SimpleNamespace(params=params)
    assert profile(rt, "2026") == {"institution_name": "Prior institution"}
    assert all(day == "2026-12-31" for _, day in params.calls)
    assert profile(rt, "2027") == {"institution_name": "Later institution"}
