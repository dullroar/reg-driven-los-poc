"""The optional additional case remains fictional and produces no legal safe harbor."""

import shutil
from pathlib import Path

from los.cli import main
from los.demo import run_portfolio
from los.operations import call_operation, open_session


def test_mla_portfolio_isolated_fictional_source_and_primary_obligor(tmp_path):
    folder = tmp_path / "scenario"
    folder.mkdir()
    shutil.copy("data/demo/portfolio/19-fictional-mla-screen.json", folder)
    db = tmp_path / "demo.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    values = run_portfolio(db, folder)["19-fictional-mla-screen"]
    with open_session(db) as rt:
        result = call_operation(
            rt,
            "u-exam",
            "mla_draft.assess",
            path={"application_id": values["app"], "credit_request_id": values["request"]},
        )
        application = call_operation(rt, "u-exam", "applications.get", path={"application_id": values["app"]})
        person = next(p for p in application.data["parties"] if p["party_id"] == values["party"])
        assert person["role"] == "applicant" and person["liability"] == "primary"
        request = next(r for r in application.data["credit_requests"] if r["credit_request_id"] == values["request"])
        assert any(
            c["collateral_id"] == values["collateral"] and c["collateral_type"] == "equipment"
            for c in request["collateral"]
        )
        purchase = [p for p in request["purposes"] if p["use_of_proceeds"] == "machinery_equipment"]
        cash = [p for p in request["purposes"] if p["use_of_proceeds"] == "other"]
        assert len(purchase) == len(cash) == 1
        assert str(purchase[0]["amount"]) == "12000.00"
        assert purchase[0]["property_improved_or_acquired"] == values["collateral"]
        assert str(cash[0]["amount"]) == "12000.00"
        assert result.ok, result.data
        assert result.data["transaction_scope"] == "potentially_covered_review"
        check = result.data["checks"][0]
        assert check["party_id"] == values["party"] and check["credit_report_id"] == values["report"]
        assert check["method"] == "fictional_bureau" and check["safe_harbor"] == "not_established"
        assert check["source"] == "fictional_bureau" and check["checked_at"] == "2027-03-03T08:30:00-06:00"
        determination = call_operation(rt, "u-exam", "determinations.list", path={"application_id": values["app"]})
        row = next(
            x for x in determination.data["items"] if x["rule_id"] == "AR-21" and x["subject_id"] == values["request"]
        )
        assert row["outcome"] == "indeterminate"
        details = call_operation(
            rt, "u-exam", "determinations.get", path={"determination_id": str(row["determination_id"])}
        )
        assert details.data["details"]["status"] == "covered_simulation"
        assert details.data["details"]["basis"] == "fictional_only"
        assert details.data["details"]["safe_harbor"] == "not_established"


def test_mla_portfolio_pre_adoption_replay(tmp_path):
    folder = tmp_path / "scenario"
    folder.mkdir()
    source = "data/demo/portfolio/19-fictional-mla-screen.json"
    scenario = Path(source)
    (folder / scenario.name).write_text(scenario.read_text().replace("2027-03-03", "2027-03-02"))
    db = tmp_path / "demo.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    values = run_portfolio(db, folder)["19-fictional-mla-screen"]
    with open_session(db) as rt:
        determination = call_operation(rt, "u-exam", "determinations.list", path={"application_id": values["app"]})
        row = next(
            x for x in determination.data["items"] if x["rule_id"] == "AR-21" and x["subject_id"] == values["request"]
        )
        assert row["outcome"] == "covered"
        details = call_operation(
            rt, "u-exam", "determinations.get", path={"determination_id": str(row["determination_id"])}
        )
        assert details.data["details"]["status"] == "covered"
        assert details.data["details"]["safe_harbor"] == "not_established"
        assert details.data["details"]["source_confidence"] == "staff_attestation_not_independently_authenticated"
        assert "32 CFR 232.3(g)" in details.data["cites"]
