"""AT-37: locked HMDA fact, parameter, and determination lineage."""

import json
from datetime import date
from decimal import Decimal

import pytest

from los.errors import ControlError
from los.reports import hmda
from los.workflow.gates.g08 import lock_quarter
from tests.reports.test_reports import COMPLIANCE, CR, QUARTER, _determine, _fact, hrt  # noqa: F401


@pytest.mark.spec("AT-37")
def test_at37_real_locked_row_preserves_all_three_source_version_types(hrt):  # noqa: F811
    row = hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)[0]

    def manifest():
        return json.loads(
            hrt.conn.execute(
                "SELECT sources FROM hmda_register_lineage WHERE credit_request_id=? AND quarter=?", (CR, QUARTER)
            ).fetchone()[0]
        )

    before = manifest()
    fact = next(x for x in before["loan_amount"] if x["kind"] == "fact")
    parameter = next(x for x in before["uli"] if x["kind"] == "parameter" and x.get("name") == "hmda_lei")
    determination = next(x for x in before["loan_purpose"] if x["kind"] == "determination" and x.get("name") == "AR-08")
    assert fact["id"] and parameter["id"] and determination["id"]
    lock_quarter(hrt, QUARTER, by="u-compliance")
    _fact(hrt, "credit_request", CR, "note_amount", Decimal("260000.00"))
    _determine(
        hrt,
        "AR-08",
        CR,
        "reportable",
        collect_demographics=True,
        hmda_purpose="refinancing",
        hmda_business_purpose_flag=False,
        exclusion_reason="",
    )
    hrt.conn.execute(
        "INSERT INTO parameter (parameter,scope,value,type,unit,effective_from,mark,source,decision,"
        "approved_by,approved_at) VALUES ('hmda_lei','institution','FICTIONAL00000000000','Text','',"
        "'2027-06-01','P','test','','test',?)",
        (hrt.clock.now().isoformat(),),
    )
    assert manifest() == before
    frozen = hrt.conn.execute(
        'SELECT "row" FROM hmda_register_row WHERE credit_request_id=? AND quarter=?', (CR, QUARTER)
    ).fetchone()
    assert json.loads(frozen[0])["loan_amount"] == row["loan_amount"]
    assert hrt.store.get("credit_request", CR, "note_amount").fact_id != fact["id"]
    current = hrt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id='AR-08' AND subject_id=? AND superseded_at IS NULL",
        (CR,),
    ).fetchone()[0]
    assert current != determination["id"]
    assert hrt.params.get("hmda_lei", date(2027, 12, 31))[1] != parameter["id"]
    with pytest.raises(ControlError, match="locked"):
        hmda.build_quarter(hrt, QUARTER, by="u-compliance", user_roles=COMPLIANCE)
