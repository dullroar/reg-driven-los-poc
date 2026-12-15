"""The exact dated policy reader can permit or hold evidence capture."""

from dataclasses import replace
from datetime import date

import pytest

from los import suite_data
from los.services import ybs_experience
from tests.api import test_rdd_escrow_evidence as escrow
from tests.api import test_rdd_ybs_experience as experience

D06 = "lender.d06.experience_range_review"
D09 = ("lender.d09.default_exemption", "lender.d09.independent_exception_support")
QM_SEPARATE = "lender.d09.qm_separate"


def _withheld_policy(key, selector_day, mode, seen):
    real = suite_data.read_los_policy_adoption

    def read(conn, candidate, day, **kwargs):
        state = real(conn, candidate, day, **kwargs)
        seen.append((candidate, day, state.status))
        if (candidate, day) != (key, selector_day):
            return state
        assert state.status == "active" and state.selected is not None
        if mode == "changed":
            return replace(state, selected=replace(state.selected, value="Different decision policy"))
        return replace(state, status="review", selected=None)

    return read


@pytest.mark.parametrize("mode", ["changed", "missing"])
def test_d06_selected_planned_date_does_not_admit_unknown_experience_policy(api, monkeypatch, mode):
    document = experience.prepare(api)
    observation = experience.value(api, document)
    selected_day = date.fromisoformat(observation["planned_origination_date"])
    seen = []
    with monkeypatch.context() as scoped:
        scoped.setattr(ybs_experience, "read_los_policy_adoption", _withheld_policy(D06, selected_day, mode, seen))
        held = experience.save(api, observation, document)
    assert held.status_code == 422 and "experience policy needs review" in held.text
    assert seen == [(D06, selected_day, "active")]
    proved = experience.save(api, observation, document)
    assert proved.status_code == 200, proved.text
    selected = proved.json()["facts"][experience.ATTRIBUTE]["value"]["policy_selection"]
    assert selected["key"] == D06 and selected["row_id"] == "d06-experience-range-review"


@pytest.mark.parametrize("key", (*D09, QM_SEPARATE))
@pytest.mark.parametrize("day_field", ["act", "event"])
@pytest.mark.parametrize("mode", ["changed", "missing"])
def test_d09_assessment_holds_when_a_required_setting_is_unproved(api, monkeypatch, key, day_field, mode):
    document, _ = escrow.prepare(api)
    observation = escrow.assessment(document)
    selected_day = date.fromisoformat("2027-03-03" if day_field == "act" else observation["event_date"])
    seen = []
    with monkeypatch.context() as scoped:
        scoped.setattr(suite_data, "read_los_policy_adoption", _withheld_policy(key, selected_day, mode, seen))
        held = escrow.save(api, escrow.ASSESS, observation, document, user=escrow.UNDERWRITER)
    assert held.status_code == 422 and "dated D09 policy" in held.text
    assert (key, selected_day, "active") in seen
    proved = escrow.save(api, escrow.ASSESS, observation, document, user=escrow.UNDERWRITER)
    assert proved.status_code == 200, proved.text
    stored = proved.json()["facts"][escrow.ASSESS]["value"]
    assert stored["evidence_status"] == "attested_only"
    assert {item["key"] for item in stored["policy_rows"]} == set(D09)
