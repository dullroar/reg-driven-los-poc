#!/usr/bin/env python3
# Run me when: checking the frozen issue accounting for the joined proof.
"""Check local issue ledger artifacts against the verified Foundation release."""

import ast
import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from los.review.contract import _validate  # noqa: E402

BASELINE_SHA256 = "c13abd732a93f07ac7f8a59ee09e3374f4fecb4a463aef8ffb725aa4c8b8c55d"

WIRE_SCOPES = {
    "LOS-012": (
        "foundation-1.1:esign-withdrawal-dates",
        "docs/mapping/notices.csv",
        "esign",
        "withdrawal exact time",
        "tests/review/test_esign_mapping.py:test_same_day_withdrawal_keeps_times_only_in_evidence",
    ),
    "LOS-018": (
        "foundation-1.1:vmi-minimized",
        "docs/mapping/notices.csv",
        "vmi",
        "application date and purchase or applicant scope",
        "tests/review/test_notices.py:test_vmi_scoped_dwelling_stays_distinct_from_monitoring_answers",
    ),
    "LOS-038": (
        "foundation-1.1:ecoa-valuation-copy",
        "docs/mapping/notices.csv",
        "ecoa",
        "valuation notice copies waiver and delivery",
        "tests/review/test_notices.py:test_ecoa_valuation_authority_is_pinned_but_not_in_native_11",
    ),
    "LOS-009": (
        "foundation-1.1:cev-single-valuation",
        "docs/mapping/collateral.csv",
        "cev",
        "transaction_date",
        "tests/review/test_collateral.py:test_recorded_collateral_cases_route_with_provenance_and_missing_values",
    ),
}


def check_document(root):
    data = root / "suite_data"
    document = json.loads((root / "docs/rdd-issues.json").read_bytes())
    schema = json.loads((data / "contracts/issue-disposition.json").read_bytes())
    _validate(document, schema, schema)
    seed_bytes = (data / "inventory/issues.csv").read_bytes()
    if hashlib.sha256(seed_bytes).hexdigest() != BASELINE_SHA256 or document["baseline_sha256"] != BASELINE_SHA256:
        raise ValueError("issue ledger uses a different baseline")
    repo = "reg-driven-los-poc"
    if document["repository"] != repo:
        raise ValueError("issue ledger belongs to another repository")
    seeds = {
        row["seed_id"]: row for row in csv.DictReader(io.StringIO(seed_bytes.decode())) if row["repository"] == repo
    }
    with (data / "inventory/policy.csv").open(encoding="utf-8", newline="") as stream:
        assigned = {row["id"]: row["key"] for row in csv.DictReader(stream) if row["kind"] == "lender_seed"}
    records = document["records"]
    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)) or set(ids) != set(seeds):
        raise ValueError("missing or duplicate issue results")
    for record in records:
        seed = seeds[record["id"]]
        actual = (
            record["kind"],
            record["repository"],
            record["seed_id"],
            record["native_identity"],
            record["locator"],
            record["planned_route"],
            record["status"],
        )
        expected = (
            "seed",
            repo,
            seed["seed_id"],
            seed["heading_or_file_id"],
            seed["pinned_issue"],
            seed["first_action"],
            seed["baseline_status"],
        )
        if actual != expected:
            raise ValueError(f"stale issue or unsupported closure: {seed['seed_id']}")
        for field in ("authority_refs", "evidence_refs"):
            if len(record[field]) != len(set(record[field])):
                raise ValueError(f"duplicate {field}: {seed['seed_id']}")
        decision = [seed["lender_decision"]] if seed["lender_decision"] else []
        keys = [assigned[seed["seed_id"]]] if decision else []
        if (
            record["decision_ids"] != decision
            or record["configuration_keys"] != keys
            or record["lender_choice_implemented"]
            or not record["residual_gap"].strip()
        ):
            raise ValueError(f"unsupported lender implementation or missing disposition: {seed['seed_id']}")
    with (root / "docs/rdd-issues.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    expected_rows = [
        {key: " | ".join(value) if isinstance(value, list) else str(value) for key, value in record.items()}
        for record in records
    ]
    live_fields = {
        "live_disposition",
        "live_evidence",
        "live_residual",
        "live_next_proof",
        "counsel_review_required_before_production",
        "live_setting_key",
        "live_setting_evidence",
        "live_setting_test",
        "live_wire_scope",
    }
    baseline_fields = set(expected_rows[0])
    if len(rows) != len(expected_rows) or any(
        {key: row.get(key) for key in baseline_fields} != expected
        for row, expected in zip(rows, expected_rows, strict=True)
    ):
        raise ValueError("CSV and Foundation issue ledger differ")
    allowed = {
        "Authority": {"deferred_legal_boundary", "reconciled_authority"},
        "Boundary": {"excluded_boundary_verified"},
        "Build": {"policy_bound_residual", "behavior_proved_residual", "wire_scope_limit"},
        "Decision": {"policy_implemented", "policy_bound_residual", "excluded_boundary_verified"},
        "Proof": {"policy_bound_residual", "behavior_proved_residual"},
        "Trace": {"behavior_proved_residual", "trace_partial_verified", "trace_reconciled"},
    }
    with (root / "docs/rdd-mapping.csv").open(encoding="utf-8", newline="") as stream:
        settings = {
            (r["key"], r["reader"], r["test"])
            for r in csv.DictReader(stream)
            if r["kind"] == "setting" and r["status"] in {"mapped", "verified_boundary"}
        }
    for row in rows:
        if set(row) != baseline_fields | live_fields or row["live_disposition"] not in allowed.get(
            row["planned_route"], set()
        ):
            raise ValueError(f"invalid live fields or disposition: {row['id']}")
        if not all(row[field].strip() for field in ("live_evidence", "live_residual", "live_next_proof")):
            raise ValueError(f"missing live evidence or residual: {row['id']}")
        scope = WIRE_SCOPES.get(row["id"])
        if row["live_disposition"] == "wire_scope_limit" or row["live_wire_scope"]:
            if not scope or row["live_disposition"] != "wire_scope_limit" or row["live_wire_scope"] != scope[0]:
                raise ValueError(f"unsupported Foundation 1.1 wire scope: {row['id']}")
            lock = json.loads((root / "suite.lock.json").read_text())
            refs = row["live_evidence"].split(" | ")
            if lock.get("contract_version") != "1.1" or scope[1] not in refs or scope[4] not in refs:
                raise ValueError(f"wire scope lacks release or evidence: {row['id']}")
            with (root / scope[1]).open(newline="", encoding="utf-8") as stream:
                mapping = list(csv.DictReader(stream))
            expected_text = {
                "LOS-012": "wire 1.1 case has dates only",
                "LOS-018": "native wire 1.1 lacks the 1.2 supplement",
                "LOS-038": "not projected by action_case",
                "LOS-009": "one approved booked mortgage and one relied-on original valuation",
            }[row["id"]]
            if not any(
                r["domain"] == scope[2] and r["field"] == scope[3] and expected_text in " ".join(r.values())
                for r in mapping
            ):
                raise ValueError(f"wire mapping row missing: {row['id']}")
        native_path = f"docs/spec/issues/{row['native_identity']}.md"
        refs = row["live_evidence"].split(" | ")
        if native_path not in refs:
            raise ValueError(f"missing native issue evidence: {row['id']}")
        if row["planned_route"] == "Authority" and row["live_disposition"] not in {
            "deferred_legal_boundary",
            "reconciled_authority",
        }:
            raise ValueError(f"invalid authority disposition: {row['id']}")
        if row["live_disposition"] in {
            "behavior_proved_residual",
            "excluded_boundary_verified",
            "trace_partial_verified",
            "trace_reconciled",
        } and not any(ref.startswith("tests/") and ":" in ref for ref in refs):
            raise ValueError(f"missing focused proof: {row['id']}")
        if row["planned_route"] == "Authority" and not any(
            ref.startswith("https://") for ref in row["live_evidence"].split(" | ")
        ):
            raise ValueError(f"missing authority reference: {row['id']}")
        if row["planned_route"] == "Authority" and row["counsel_review_required_before_production"] != "true":
            raise ValueError(f"missing counsel boundary: {row['id']}")
        if row["counsel_review_required_before_production"] not in {"true", "false"}:
            raise ValueError(f"invalid counsel flag: {row['id']}")
        for ref in row["live_evidence"].split(" | "):
            if ref.startswith("https://"):
                host = urlparse(ref).hostname or ""
                if not (host == "gov" or host.endswith(".gov")):
                    raise ValueError(f"invalid authority reference: {row['id']}")
                continue
            path, separator, symbol = ref.partition(":")
            source = root / path
            if not source.is_file():
                raise ValueError(f"missing live evidence reference: {row['id']}")
            if separator and path.endswith(".py"):
                names = {
                    node.name
                    for node in ast.walk(ast.parse(source.read_text()))
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                }
                if symbol not in names:
                    raise ValueError(f"missing evidence symbol: {row['id']}")
        key = row["live_setting_key"]
        if key and (
            key != row["configuration_keys"] or not row["live_setting_evidence"] or not row["live_setting_test"]
        ):
            raise ValueError(f"invalid setting evidence: {row['id']}")
        if key and (key, row["live_setting_evidence"], row["live_setting_test"]) not in settings:
            raise ValueError(f"unmapped setting evidence: {row['id']}")
        if row["live_disposition"] == "policy_implemented" and not key:
            raise ValueError(f"policy has no setting evidence: {row['id']}")
    return records, seeds


def check_native_snapshot(root, records, seeds):
    revisions = {record["native_revision"] for record in records}
    if len(revisions) != 1:
        raise ValueError("issue records must identify one native source revision")
    revision = next(iter(revisions))
    paths = sorted(
        {urlparse(seed["pinned_issue"]).path.split("/blob/", 1)[1].split("/", 1)[1] for seed in seeds.values()}
    )
    if subprocess.run(["git", "-C", str(root), "diff", "--quiet", revision, "--", *paths]).returncode:
        raise ValueError("native issue files have changed since reconciliation")


def main():
    try:
        records, seeds = check_document(ROOT)
        check_native_snapshot(ROOT, records, seeds)
    except (OSError, ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{len(records)} frozen issue IDs accounted for")
    print(f"{len(records)} live issue IDs validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
