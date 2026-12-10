"""The HVCRE snapshot panel must distinguish the rule from an approved booking override."""

from los.clock import FixedClock
from los.rules import determinations
from los.runtime import close_runtime, open_runtime
from tests.api.test_closing import APP, REQUEST, TERMS
from tests.web.conftest import NOW, REFERENCE_DIR, sign_in
from tests.web.test_closing import (
    BOOKING,
    CLASSIFICATION,
    DISBURSEMENTS,
    REL,
    approved,  # noqa: F401
    authorize,
    consummate,
    disbursement_id,
)


def test_hvcre_snapshot_uses_effective_class_recorded_at_booking(client, approved):  # noqa: F811
    loan_id = consummate(client)
    authorize(client, loan_id)
    sign_in(client, REL)
    assert client.post(f"{DISBURSEMENTS}/{disbursement_id(client)}/release").status_code == 303
    rt = open_runtime(approved, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        prior = determinations.current(rt.conn, "AR-19", REQUEST)
        assert prior is not None and prior.outcome == "not_hvcre"
        key = determinations.request_override(
            rt.conn, prior.determination_id, "hvcre", "Fictional authority review", "u-officer"
        )
        determinations.approve_override(rt.conn, key, "u-comp", "Fictional capital review", rt.clock)
    finally:
        close_runtime(rt)
    sign_in(client, "u-closer")
    fields = {f"term_{name}": value for name, value in TERMS.items()} | CLASSIFICATION
    assert client.post(f"{BOOKING}/{loan_id}", data=fields).status_code == 303
    page = client.get(f"/applications/{APP}/loans/{loan_id}/snapshot")
    assert page.status_code == 200
    panel_start = '<section class="decision-section" aria-label="HVCRE history">'
    panel = page.text.split(panel_start, 1)[1].split("</section>", 1)[0]
    assert "HVCRE (approved override, rule gave Not HVCRE)" in panel
    assert "150" in panel
