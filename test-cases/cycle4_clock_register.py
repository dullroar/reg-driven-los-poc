"""Cycle 4 black-box clock, examiner evidence and register cases (scratch)."""

import json
from datetime import datetime
from urllib.parse import urlencode

from cases import case
from flows import build_consumer_home, outcomes, record, set_clock
from harness import ADMIN, COMP, EXAM, OFFICER, Case

import data as d


@case("DC-F07", "Annual HMDA external evidence uses the correct reporting year and weekend")
def annual_filing_weekend(c: Case):
    for year, when, status in (
        (2024, "2025-03-04T10:00:00-06:00", "missed"),
        (2025, "2026-03-02T10:00:00-06:00", "met"),
        (2030, "2031-03-03T10:00:00-06:00", "met"),
        (2027, "2028-03-02T10:00:00-06:00", "missed"),
    ):
        # Record historical submissions after the released role catalog begins.
        # The submission instant remains the source of the filing timing.
        recorded = "2027-03-01T09:00:00-06:00" if year in (2024, 2025) else when
        set_clock(c, recorded)
        body = {
            "submitted_at": when,
            "issuing_agency": "Fictional agency",
            "acknowledgment": f"TEST-{year}",
            "certifier": "Fictional certifier",
            "supporting_document": "Fictional acknowledgment",
        }
        path = f"/reports/hmda/{year}/external-submission"
        result = c.ok(c.api.post(path, body, COMP), f"record external evidence for {year}")
        c.expect(
            (result.get("year"), result.get("status")) == (year, status),
            "the year and timing match the independently counted date",
            result,
        )
        current = c.ok(c.api.get(path, EXAM), "examiner reads external evidence")
        submission = current.get("submission", {})
        c.expect(
            submission.get("submitted_at") == when, "the recorded submission keeps its historical time", submission
        )
        c.expect(submission.get("recorded_at") == recorded, "the attestation keeps its recording time", submission)
        c.expect(
            current.get("submission", {}).get("acknowledgment") == f"TEST-{year}",
            "evidence belongs to the selected year",
            current,
        )
        again = c.ok(c.api.post(path, body, COMP), "repeat same evidence")
        c.expect(again == result, "a retry is idempotent", again)
    other = c.ok(c.api.get("/reports/hmda/2029/external-submission", EXAM), "read neighboring year")
    c.expect(other.get("submission") is None, "no evidence is attributed to a neighboring year", other)
    c.note(
        "The API records already-submitted external evidence; it does not send a filing. "
        "No public reporting-year trigger was found, so this does not prove DL-32 occurrence creation."
    )


@case("DC-F08", "Institution clock and examiner see the same reason evidence")
def institution_clock_and_evidence(c: Case):
    set_clock(c, "2027-03-01T09:00:00-06:00")
    from copy import deepcopy

    profile = deepcopy(d.HAUGEN)
    profile["borrowers"][0]["party"].update(legal_name="Fictional Clock Case", tax_id="900-00-0718")
    profile["population_of_place"] = None
    ids = build_consumer_home(c, profile)
    app = ids["app"]
    outcomes(c, app)
    set_clock(c, "2027-03-04T01:30:00Z")
    about = c.ok(c.api.get("/about"), "read the fixed clock")
    c.expect(
        datetime.fromisoformat(about["now"].replace("Z", "+00:00"))
        == datetime.fromisoformat("2027-03-04T01:30:00+00:00"),
        "clock instant is retained with its offset",
        about,
    )
    for offset in ("-05:00", "-06:00"):
        set_clock(c, f"2027-11-07T01:30:00{offset}")
        value = c.ok(c.api.get("/about"), "read the repeated-hour instant")["now"]
        c.expect(value.endswith(offset), f"the {offset} repeated-hour offset is retained", value)
    set_clock(c, "2027-03-09T09:00:00-06:00")
    c.ok(c.api.post("/jobs/daily", {"today": "2027-03-09"}, ADMIN), "evaluate the missed deadline")
    views = {}
    for role in (COMP, EXAM):
        result = c.ok(c.api.get(f"/applications/{app}/regimes", role), f"read regime evidence as {role}")
        views[role] = result["regimes"]

    def reason(regimes, rule):
        return [r for mark in regimes for r in mark.get("reasons", []) if r.get("rule") == rule]

    for rule in ("DL-01", "AR-10"):
        left, right = reason(views[COMP], rule), reason(views[EXAM], rule)
        c.expect(
            bool(left) and left == right,
            f"both roles see the same {rule} reason and citation",
            {"compliance": left, "examiner": right},
        )
    for citation, url in (
        ("12 CFR 1002.9(c)(1)", "https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"),
        (
            "15 U.S.C. 1681m(a)",
            "https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681m.htm",
        ),
    ):
        query = urlencode({"citation": citation})
        linked = c.ok(c.api.get(f"/citations/resolve?{query}", EXAM), "resolve the official citation")
        c.expect(linked["parts"] == [{"text": citation, "url": url}], "citation links to the official source", linked)
    c.note(
        "Keyboard activation and local-time text require the separate real browser walk; "
        "these API checks alone do not prove them."
    )


@case("DC-D04", "HMDA lock holds an unresolved case and preserves the locked row")
def hmda_lock_evidence(c: Case):
    from copy import deepcopy

    set_clock(c, "2027-07-05T09:00:00-05:00")
    profile = deepcopy(d.HAUGEN)
    profile["borrowers"][0]["party"].update(legal_name="Fictional Register Case", tax_id="900-00-0719")
    profile["collateral"].pop("hmda_primary_agricultural_use", None)
    ids = build_consumer_home(c, profile)
    app, request, collateral = ids["app"], ids["request"], ids["collateral"]
    c.ok(c.api.post(f"/applications/{app}/withdraw", {}, OFFICER), "record the actual final withdrawal")
    current = outcomes(c, app)
    c.expect(current.get("AR-08") == "indeterminate", "agricultural property use is unresolved", current.get("AR-08"))
    c.ok(c.api.post("/reports/hmda/2027Q3/build", {}, COMP), "build the initial quarter")
    refused = c.api.post("/reports/hmda/2027Q3/lock", {}, COMP)
    app_info = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read the application")
    number = app_info.get("application_number") or app
    errors = refused.error.get("blockers", [])
    c.need(
        refused.status == 409
        and any(
            x.get("code") in ("AR-08_INDETERMINATE", "AR-08_MISSING")
            and request in x.get("text", "")
            and number in x.get("text", "")
            for x in errors
        ),
        "lock identifies the exact unresolved AR-08",
        refused.body,
    )
    record(c, "collateral", collateral, {"hmda_primary_agricultural_use": "N"}, source="document")
    c.expect(outcomes(c, app).get("AR-08") == "reportable", "documented use establishes reporting")
    for party in ids["parties"]:
        c.ok(
            c.api.post(
                f"/applications/{app}/monitoring",
                {
                    "party_id": party,
                    "values": {
                        "sex": "female",
                        "collection_context": json.dumps({"channel": "in_person", "present": True}),
                    },
                },
                OFFICER,
            ),
            "record the fictional monitoring response",
        )
    c.ok(c.api.post("/reports/hmda/2027Q3/build", {}, COMP), "rebuild the quarter")
    rows = c.ok(c.api.get("/reports/hmda/2027Q3", COMP), "read the open quarter")
    c.expect(
        not rows["problems"] and any(x["credit_request_id"] == request for x in rows["rows"]),
        "the target row is valid",
        rows["problems"],
    )
    c.ok(c.api.post("/reports/hmda/2027Q3/lock", {}, COMP), "lock the register")
    before = c.ok(c.api.get("/reports/hmda/2027Q3", COMP), "read the locked row")
    target = next(x for x in before["rows"] if x["credit_request_id"] == request)
    record(
        c,
        "collateral",
        collateral,
        {"census_tract": "19169010200"},
        source="third_party",
        reason="Fictional correction",
    )
    after = c.ok(c.api.get("/reports/hmda/2027Q3", COMP), "read the frozen row again")
    c.expect(
        next(x for x in after["rows"] if x["credit_request_id"] == request) == target,
        "the locked row is unchanged",
        after,
    )
    rebuild = c.api.post("/reports/hmda/2027Q3/build", {}, COMP)
    c.expect(
        rebuild.status == 403
        and rebuild.error.get("code") == "control"
        and "locked" in rebuild.error.get("message", "").lower(),
        "the locked quarter cannot be rebuilt",
        rebuild.body,
    )
    exam = c.ok(c.api.get("/reports/hmda/2027Q3", EXAM), "examiner reads locked rows")
    c.expect(all("monitoring" not in item for item in exam["rows"]), "examiner monitoring is withheld")
    c.note(
        "A separate controlled fixture is needed for contradictory workflow state and captured source-version "
        "identity; this HTTP case does not claim either."
    )
