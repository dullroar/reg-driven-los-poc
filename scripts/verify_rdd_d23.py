"""Run me when: I verify redacted monitoring requests, context and review isolation."""

import json
import os
import sys
import tempfile
from pathlib import Path

from verify_rdd_join import _http, _initialize, _reviewer_identity, open_session, snapshot
from verify_rdd_portfolio import _views

from los.reports.hmda_fig_monitoring import role_cells

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "test-cases"))

from cases import d, outcomes  # noqa: E402
from flows import build_consumer_home, set_clock  # noqa: E402
from harness import OFFICER, UW1, Api, Case, CaseResult  # noqa: E402

COMPLIANCE = "u-comp"
DECLINED = {"ethnicity": True, "race": True, "sex": True}


def _review_digest(database, application, request):
    with open_session(database) as runtime:
        captured = snapshot(runtime, application, request, "examiner")
    if any("monitoring" in item.get("case", {}) for item in captured["cases"]):
        raise ValueError("joined review included a restricted record")
    return captured["input_digest"]


def _record(case, path, party, context, *, refused=False):
    values = {"collection_context": json.dumps(context)}
    if refused:
        values["applicant_declined"] = json.dumps(DECLINED)
    response = case.ok(
        case.api.post(path, {"party_id": party, "values": values}, OFFICER),
        "record the redacted monitoring context",
    )
    if set(response) != {"ok", "party_id", "attributes"} or not response["ok"]:
        raise ValueError("the recording response exposed a restricted value")


def _run(api, database, channel):
    case = Case(Api(str(api.client.base_url)), CaseResult("D23", "Recorded application monitoring context"))
    set_clock(case, "2027-03-01")
    ids = build_consumer_home(case, d.LINDQVIST, channel="online")
    app, request = ids["app"], ids["request"]
    primary, coapplicant = ids["parties"]
    case.ok(
        case.api.post(f"/applications/{app}/assignment", {"assigned_officer_user_id": OFFICER}, OFFICER),
        "assign the reviewing loan officer",
    )
    outcomes(case, app)
    path = f"/applications/{app}/monitoring"
    required = case.ok(case.api.get(path + "/request", OFFICER), "read the local request decision")
    if not required["requested"] or "AR-07" not in required["basis"]:
        raise ValueError("the synthetic mortgage did not establish its monitoring request scope")
    case.ok(
        case.api.post(
            f"/applications/{app}/notices/N-10/send",
            {"recipient_party_id": primary, "method": "us_mail"},
            OFFICER,
        ),
        "record the written monitoring request in the synthetic file",
    )

    before = _review_digest(database, app, request)
    _record(case, path, primary, {"channel": channel, "present": True}, refused=True)
    _record(case, path, coapplicant, {"present": False})
    for party in (primary, coapplicant):
        denied = case.api.get(path + f"?party_id={party}", UW1)
        if denied.status != 403 or "values" in denied.body:
            raise ValueError("the underwriter received restricted answers")
    reads = case.ok(case.api.get(path + "/access-log", COMPLIANCE), "read the control audit")["items"]
    if sum(item["action"] == "read" and not item["allowed"] and item["user_id"] == UW1 for item in reads) != 2:
        raise ValueError("the refused monitoring reads were not recorded against both applicants")

    expected_primary = ("", "", "") if channel == "online_video" else ("3", "6", "3")
    for party, co, numbers, expected in (
        (primary, False, (19, 33, 51), expected_primary),
        (coapplicant, True, (25, 41, 52), ("3", "6", "3")),
    ):
        authorized = case.ok(
            case.api.get(path + f"?party_id={party}", COMPLIANCE),
            "read the synthetic context",
        )["values"]
        cells = role_cells(authorized, co=co, channel="online")
        if tuple(cells[number][0] for number in numbers) != expected:
            raise ValueError("the video and absent co-applicant paths did not remain distinct")
    _views(api, database, app, request, channel)
    if _review_digest(database, app, request) != before:
        raise ValueError("restricted monitoring evidence affected the joined review input")


def main():
    pin = _reviewer_identity()
    os.environ.setdefault("RDD_REVIEW_REF_KEY", "synthetic-d23-local-reference-key-only")
    with tempfile.TemporaryDirectory(prefix="d23-offline-") as folder:
        root = Path(folder)
        for channel in ("online_video", "online_no_video"):
            database = root / f"{channel}.sqlite3"
            _initialize(database, root / f"{channel}-seed")
            with _http(database) as api:
                _run(api, database, channel)
    if _reviewer_identity() != pin:
        raise ValueError("the monitoring witness reviewer changed during evaluation")
    print("Written request, video and non-video context, absent co-applicant and wire isolation verified.")


if __name__ == "__main__":
    main()
