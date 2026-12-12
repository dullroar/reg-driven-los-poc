#!/usr/bin/env python3
"""Collect, run and verify CI test shards.

Run me when: CI must run and verify the complete pytest inventory across runners.

prepare --groups 2|4 --dir DIR --sha SHA --run-id ID --attempt N
run --dir DIR --sha SHA --run-id ID --attempt N --group catalog|0..N-1 [--workers N]
verify --dir DIR --sha SHA --run-id ID --attempt N

Copy manifest.json to each runner; copy catalog.json to each shard runner, then
copy each shard-N.json and catalog.json to the verifier. Use one directory per
run and group count. Every command checks the current Git HEAD. The verifier
requires successful setup reports for every collected ID.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = "tests/test_catalog.py"
# Hundredths of seconds, measured with four local workers on the landed suite.
# Sums include setup/call/teardown and may overlap for subtests. New modules use
# 26 (0.26 seconds, the measured module median). Weights affect placement only, never collection or selection.
WEIGHTS = dict(
    line.rsplit(" ", 1)
    for line in """
tests/api/test_a04_flood_escrow.py 127
tests/api/test_a12_hmda_completion.py 116
tests/api/test_a12_review_completion.py 215
tests/api/test_a12_trid_completion.py 173
tests/api/test_a12_valuation_completion.py 162
tests/api/test_a13_closing_groups.py 797
tests/api/test_a13_n04.py 126
tests/api/test_a14_flood_completion.py 199
tests/api/test_a14_flood_duty_recurrence.py 177
tests/api/test_application_number.py 239
tests/api/test_applications.py 271
tests/api/test_appraiser.py 180
tests/api/test_assignment.py 174
tests/api/test_b02_guarantee_signatures.py 148
tests/api/test_b02_guarantees.py 104
tests/api/test_b03_originator_recording.py 322
tests/api/test_b06_rating_assessment.py 188
tests/api/test_c03_respa_x_manual.py 620
tests/api/test_c06_mapr_gate_draft.py 455
tests/api/test_c06_mla_terms_gate_draft.py 180
tests/api/test_c06_regz_evidence_draft.py 118
tests/api/test_c07_at49_routes_private.py 206
tests/api/test_closing.py 467
tests/api/test_compliance_file.py 443
tests/api/test_core.py 125
tests/api/test_credit_reports.py 110
tests/api/test_d01_stop_draft.py 126
tests/api/test_deadlines_events.py 123
tests/api/test_decisions.py 454
tests/api/test_determinations.py 297
tests/api/test_facts.py 206
tests/api/test_feedback.py 275
tests/api/test_headless_scenario.py 718
tests/api/test_hmda_closing_disclosure_facts.py 1151
tests/api/test_joint_intent_offer.py 197
tests/api/test_mla_coverage_draft.py 179
tests/api/test_names.py 105
tests/api/test_notices_fees.py 773
tests/api/test_openapi.py 122
tests/api/test_operation_roles.py 164
tests/api/test_regimes.py 241
tests/api/test_relationships.py 374
tests/api/test_reports.py 242
tests/api/test_respa_counseling.py 303
tests/api/test_respa_evidence.py 220
tests/api/test_respa_referral_projection_draft.py 144
tests/api/test_reviews.py 135
tests/api/test_roles.py 374
tests/api/test_score_notices.py 239
tests/api/test_scorecard.py 141
tests/api/test_t03_provider_list.py 159
tests/api/test_t08_loan_estimate_evidence.py 169
tests/api/test_worklists.py 180
tests/controls/test_ic_1_seed_demo.py 1670
tests/db/test_load_clock.py 640
tests/db/test_loader.py 322
tests/demo/test_compliance_marks.py 1184
tests/demo/test_portfolio.py 3600
tests/notices/test_n04_n11.py 101
tests/reports/test_compliance_file.py 655
tests/reports/test_hmda_cost_fields.py 1097
tests/reports/test_hmda_lar.py 327
tests/services/test_t05_dated_pricing.py 154
tests/services/test_t09_corrected_closing_disclosure_end_to_end.py 3683
tests/test_demo_command.py 2492
tests/test_runtime.py 410
tests/web/test_admin.py 120
tests/web/test_applications.py 312
tests/web/test_appraiser.py 134
tests/web/test_b06_rating_consumers.py 344
tests/web/test_closing.py 182
tests/web/test_compliance.py 351
tests/web/test_compliance_file.py 575
tests/web/test_credit_reports.py 213
tests/web/test_d01_more_stop.py 109
tests/web/test_d01_trace_fold_draft.py 138
tests/web/test_d02_hidden_direct_forms.py 372
tests/web/test_d02_valuation_hidden_relied.py 205
tests/web/test_d03_application_lists.py 156
tests/web/test_d04_form_polish.py 171
tests/web/test_dashboard.py 808
tests/web/test_decision.py 483
tests/web/test_feedback.py 215
tests/web/test_forms.py 128
tests/web/test_help.py 322
tests/web/test_home.py 896
tests/web/test_notices.py 306
tests/web/test_override_refusal.py 147
tests/web/test_reports.py 438
tests/web/test_screen_helpers.py 938
tests/web/test_shell.py 137
tests/web/test_spec_pages.py 136
tests/web/test_start.py 308
tests/web/test_text_applications.py 6873
tests/web/test_text_closing.py 2645
tests/web/test_text_compliance.py 17994
tests/web/test_text_compliance_file.py 338
tests/web/test_text_dashboard.py 136
tests/web/test_text_decision.py 7292
tests/web/test_text_feedback.py 102
tests/web/test_text_home.py 418
tests/web/test_text_reports_admin.py 15042
tests/web/test_text_start.py 581
tests/web/test_walk_links.py 167
tests/web/test_walk_repairs.py 318
tests/workflow/test_gates_g05_g07.py 140
tests/workflow/test_s09_flood_coverage.py 128
""".strip().splitlines()
)


def sha():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def module(node):
    return node.split("::", 1)[0]


def unique(nodes, label):
    if not nodes or len(nodes) != len(set(nodes)):
        raise ValueError(f"{label}: empty or duplicate node IDs")


def partition(nodes, groups):
    unique(nodes, "collection")
    by_module = defaultdict(list)
    for node in nodes:
        by_module[module(node)].append(node)
    catalog = sorted(by_module.pop(CATALOG, []))
    unique(catalog, "catalog")
    bins = [[] for _ in range(groups)]
    totals = [0] * groups
    for name in sorted(by_module, key=lambda p: (-int(WEIGHTS.get(p, "26")), p)):
        index = min(range(groups), key=lambda i: (totals[i], i))
        bins[index].extend(sorted(by_module[name]))
        totals[index] += int(WEIGHTS.get(name, "26"))
    for index, shard in enumerate(bins):
        unique(shard, f"shard {index}")
    return {"catalog": catalog, **{str(i): v for i, v in enumerate(bins)}}, totals


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        json.dump(obj, f, sort_keys=True, indent=2)
        f.write("\n")
        temp = f.name
    os.replace(temp, path)


def read_json(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


# pytest loads this module on the controller and workers. Only the controller
# writes the report. xdist forwards setup reports to pytest_runtest_logreport.
_collected = []
_started = []
_outcomes = []


def pytest_collection_finish(session):
    if not hasattr(session.config, "workerinput"):
        _collected.extend(item.nodeid for item in session.items)


def pytest_runtest_logreport(report):
    if report.when == "setup":
        _started.append(report.nodeid)
    if report.skipped or hasattr(report, "wasxfail"):
        _outcomes.append(
            {
                "nodeid": report.nodeid,
                "phase": report.when,
                "outcome": report.outcome,
                "reason": str(getattr(report, "wasxfail", report.longrepr)),
            }
        )


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get("LOS_SHARD_REPORT")
    if path and not hasattr(session.config, "workerinput"):
        write_json(
            Path(path),
            {"collected": _collected, "started": _started, "outcomes": _outcomes, "exitstatus": int(exitstatus)},
        )


def invoke_pytest(args):
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "report.json"
        env = os.environ.copy()
        env["LOS_SHARD_REPORT"] = str(report)
        env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "scripts"), env.get("PYTHONPATH", "")])
        # Do not allow a caller's pytest options to alter selection or scheduling.
        env.pop("PYTEST_ADDOPTS", None)
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/dev.py"), "test", "-p", "ci_test_shards", *args],
            cwd=ROOT,
            env=env,
            check=False,
        )
        if result.returncode or not report.exists():
            raise ValueError(f"pytest failed or did not produce a report (exit {result.returncode})")
        data = read_json(report)
        if data["exitstatus"] != 0:
            raise ValueError("pytest reported failure")
        return data


def collect():
    data = invoke_pytest(["--collect-only"])
    unique(data["collected"], "collection")
    return sorted(data["collected"])


def identity(manifest):
    if manifest["sha"] != sha():
        raise ValueError("checkout SHA does not match manifest")
    if not manifest["run_id"] or not manifest["attempt"]:
        raise ValueError("missing run identity")


def validate_manifest(manifest):
    if manifest["groups"] not in (2, 4):
        raise ValueError("invalid group count")
    groups = ["catalog", *map(str, range(manifest["groups"]))]
    if set(manifest["shards"]) != set(groups):
        raise ValueError("invalid group names")
    inventory = manifest["inventory"]
    unique(inventory, "inventory")
    combined = [node for group in groups for node in manifest["shards"][group]]
    unique(combined, "shards")
    if Counter(inventory) != Counter(combined):
        raise ValueError("shards differ from inventory")
    expected, _ = partition(inventory, manifest["groups"])
    if manifest["shards"] != expected:
        raise ValueError("invalid partition")
    return groups


def validate_artifact(artifact, manifest, group):
    if any(artifact.get(k) != manifest[k] for k in ("sha", "run_id", "attempt", "groups")):
        raise ValueError(f"{group}: artifact identity mismatch")
    if artifact.get("group") != group or artifact.get("exitstatus") != 0:
        raise ValueError(f"{group}: failed or wrong group")
    if not isinstance(artifact["outcomes"], list):
        raise ValueError(f"{group}: invalid outcomes")
    started = artifact["started"]
    unique(started, group)
    if Counter(started) != Counter(manifest["shards"][group]):
        raise ValueError(f"{group}: execution differs from inventory")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--groups", type=int, choices=[2, 4], required=True)
    run = sub.add_parser("run")
    run.add_argument("--group", required=True)
    run.add_argument("--workers", type=int, default=1)
    verify = sub.add_parser("verify")
    for command in (prepare, run, verify):
        command.add_argument("--dir", type=Path, required=True)
        command.add_argument("--sha", required=True)
        command.add_argument("--run-id", required=True)
        command.add_argument("--attempt", required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            manifest = {"sha": args.sha, "run_id": args.run_id, "attempt": args.attempt, "groups": args.groups}
            identity(manifest)
            inventory = collect()
            shards, totals = partition(inventory, args.groups)
            manifest.update(inventory=inventory, shards=shards, weights=totals)
            write_json(args.dir / "manifest.json", manifest)
            print(f"Prepared {sum(map(len, shards.values()))} nodes; shard weights: {totals}")
        else:
            manifest = read_json(args.dir / "manifest.json")
            identity(manifest)
            if any(manifest[k] != getattr(args, k) for k in ("sha", "run_id", "attempt")):
                raise ValueError("expected identity does not match manifest")
            groups = validate_manifest(manifest)
            if args.command == "run":
                group = args.group
                if group not in groups or args.workers < 1 or (group == "catalog" and args.workers != 1):
                    raise ValueError("invalid group or worker count")
                dest = args.dir / ("catalog.json" if group == "catalog" else f"shard-{group}.json")
                dest.unlink(missing_ok=True)
                if group != "catalog":
                    validate_artifact(read_json(args.dir / "catalog.json"), manifest, "catalog")
                nodes = manifest["shards"][group]
                unique(nodes, group)
                options = [] if args.workers == 1 else ["-n", str(args.workers)]
                report = invoke_pytest([*options, *sorted({module(node) for node in nodes})])
                artifact = {k: manifest[k] for k in ("sha", "run_id", "attempt", "groups")}
                artifact.update(
                    group=group, started=report["started"], outcomes=report["outcomes"], exitstatus=report["exitstatus"]
                )
                validate_artifact(artifact, manifest, group)
                write_json(dest, artifact)
                print(f"{group}: ran {len(nodes)} nodes")
            else:
                expected_files = {"catalog.json", *(f"shard-{i}.json" for i in range(manifest["groups"]))}
                actual_files = {p.name for p in args.dir.glob("shard-*.json")} | (
                    {"catalog.json"} if (args.dir / "catalog.json").exists() else set()
                )
                if actual_files != expected_files:
                    raise ValueError("missing or unexpected execution artifacts")
                for group in groups:
                    path = args.dir / ("catalog.json" if group == "catalog" else f"shard-{group}.json")
                    validate_artifact(read_json(path), manifest, group)
                print(f"Verified {len(manifest['inventory'])} nodes across catalog and {manifest['groups']} shards")
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"ci_test_shards: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
