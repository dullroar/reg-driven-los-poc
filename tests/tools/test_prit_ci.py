"""Exercise the merge gate with a fake GitHub API; no network or merge calls."""

import copy
import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HEAD, BASE, CANDIDATE = "a" * 40, "b" * 40, "c" * 40
PIN = "11d5960a326750d5838078e36cf38b85af677262"


def fixture():
    pr = {
        "state": "open",
        "mergeable": True,
        "head": {"sha": HEAD, "ref": "topic", "repo": {"id": 1}},
        "base": {"sha": BASE, "repo": {"id": 1}},
        "merge_commit_sha": CANDIDATE,
    }
    data = {"/pulls/5": pr}
    for workflow, run_id, names in (
        ("test.yml", 10, ["prepare", "controls", "shard (0)", "shard (1)", "test"]),
        ("context.yml", 20, ["context"]),
    ):
        run = {
            "id": run_id,
            "event": "pull_request",
            "head_sha": HEAD,
            "head_branch": "topic",
            "head_repository": {"id": 1},
            "repository": {"id": 1},
            "pull_requests": [],
            "path": f".github/workflows/{workflow}",
            "status": "completed",
            "conclusion": "success",
            "run_attempt": 1,
            "run_number": run_id,
            "check_suite_id": run_id + 100,
        }
        data[f"/actions/workflows/{workflow}/runs?event=pull_request&head_sha={HEAD}&per_page=100"] = [
            {"workflow_runs": [run]}
        ]
        jobs = []
        for index, name in enumerate(names):
            job_id = run_id * 100 + index
            jobs.append(
                {
                    "id": job_id,
                    "run_id": run_id,
                    "run_attempt": 1,
                    "head_sha": HEAD,
                    "name": name,
                    "status": "completed",
                    "conclusion": "success",
                    "steps": [
                        {
                            "name": f"Run actions/checkout@{PIN}",
                            "status": "completed",
                            "conclusion": "success",
                            "started_at": "2026-01-01T00:00:00Z",
                            "completed_at": "2026-01-01T00:00:03Z",
                        }
                    ],
                }
            )
            data[f"/check-runs/{job_id}"] = {
                "id": job_id,
                "head_sha": HEAD,
                "name": name,
                "check_suite": {"id": run_id + 100},
                "app": {"slug": "github-actions"},
                "status": "completed",
                "conclusion": "success",
            }
            data[f"/actions/jobs/{job_id}/logs"] = (
                f"2026-01-01T00:00:00Z ##[group]Run actions/checkout@{PIN}\n"
                f"2026-01-01T00:00:01Z [command]/usr/bin/git log -1 --format=%H\n"
                f"2026-01-01T00:00:02Z {CANDIDATE}\n"
            )
        data[f"/actions/runs/{run_id}/attempts/1/jobs?per_page=100"] = [{"jobs": jobs}]
    for sha in (HEAD, CANDIDATE):
        data[f"/commits/{sha}/check-runs?filter=latest&per_page=100"] = [{"check_runs": []}]
        data[f"/commits/{sha}/status?per_page=100"] = {"total_count": 0, "state": "pending"}
    return data


def run_gate(tmp_path, data, head=HEAD, previous=""):
    (tmp_path / "responses.json").write_text(json.dumps(data))
    gh = tmp_path / "gh"
    gh.write_text("""#!/usr/bin/env python3
import json, os, sys
if any(arg in ('PUT', 'POST', 'DELETE', 'PATCH') for arg in sys.argv):
    sys.exit(90)
with open(os.environ['MOCK_GH_DATA']) as f:
    data = json.load(f)
path = next(x.split('repos/{owner}/{repo}', 1)[1] for x in sys.argv if x.startswith('repos/{owner}/{repo}'))
if path not in data:
    sys.exit(1)
value = data[path]
print(value if isinstance(value, str) else json.dumps(value))
""")
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "MOCK_GH_DATA": str(tmp_path / "responses.json")}
    return subprocess.run(
        [
            "bash",
            "-c",
            'source "$1"; require_pr_ci 5 "$2" "$3"',
            "test",
            str(ROOT / "scripts/prit-lib.sh"),
            head,
            previous,
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_all_green_and_stable_snapshot(tmp_path):
    data = fixture()
    first, second = run_gate(tmp_path, data), run_gate(tmp_path, data)
    assert first.returncode == second.returncode == 0, first.stderr
    assert first.stdout == second.stdout


@pytest.mark.parametrize(
    "fault",
    [
        "wrong_head",
        "stale_candidate",
        "missing_context",
        "failed_shard",
        "pending_retry",
        "partial_retry",
        "wrong_suite",
        "wrong_producer",
        "skipped",
        "other_failure",
        "status_failure",
        "api_error",
        "ambiguous_log",
        "wrong_pr",
        "wrong_workflow",
        "wrong_job_head",
        "wrong_check_head",
        "late_checkout_log",
        "cancelled_shard",
        "failed_control",
        "failed_aggregate",
    ],
)
def test_rejects_bad_evidence(tmp_path, fault):
    data = copy.deepcopy(fixture())
    test_key = f"/actions/workflows/test.yml/runs?event=pull_request&head_sha={HEAD}&per_page=100"
    context_key = f"/actions/workflows/context.yml/runs?event=pull_request&head_sha={HEAD}&per_page=100"
    run = data[test_key][0]["workflow_runs"][0]
    jobs = data["/actions/runs/10/attempts/1/jobs?per_page=100"][0]["jobs"]
    if fault == "wrong_head":
        data["/pulls/5"]["head"]["sha"] = "d" * 40
    elif fault == "stale_candidate":
        data["/pulls/5"]["merge_commit_sha"] = "d" * 40
    elif fault == "missing_context":
        data[context_key][0]["workflow_runs"] = []
    elif fault == "failed_shard":
        jobs[2]["conclusion"] = "failure"
    elif fault == "pending_retry":
        run.update(run_attempt=2, status="in_progress", conclusion=None)
    elif fault == "partial_retry":
        run["run_attempt"] = 2
        data["/actions/runs/10/attempts/2/jobs?per_page=100"] = [{"jobs": [jobs[-1]]}]
    elif fault == "wrong_suite":
        data["/check-runs/1000"]["check_suite"]["id"] = 999
    elif fault == "wrong_producer":
        data["/check-runs/1000"]["app"]["slug"] = "other"
    elif fault == "skipped":
        jobs[-1]["conclusion"] = "skipped"
    elif fault == "other_failure":
        data[f"/commits/{HEAD}/check-runs?filter=latest&per_page=100"][0]["check_runs"] = [
            {"id": 999, "status": "completed", "conclusion": "failure"}
        ]
    elif fault == "status_failure":
        data[f"/commits/{HEAD}/status?per_page=100"] = {"total_count": 1, "state": "failure"}
    elif fault == "api_error":
        del data["/check-runs/1000"]
    elif fault == "ambiguous_log":
        data["/actions/jobs/1000/logs"] *= 2
    elif fault == "wrong_pr":
        run["pull_requests"] = [{"number": 9}]
    elif fault == "wrong_workflow":
        run["path"] = ".github/workflows/other.yml"
    elif fault == "wrong_job_head":
        jobs[0]["head_sha"] = "d" * 40
    elif fault == "wrong_check_head":
        data["/check-runs/1000"]["head_sha"] = "d" * 40
    elif fault == "late_checkout_log":
        jobs[0]["steps"][0]["completed_at"] = "2026-01-01T00:00:00Z"
    elif fault == "cancelled_shard":
        jobs[2]["conclusion"] = "cancelled"
    elif fault == "failed_control":
        jobs[1]["conclusion"] = "failure"
    elif fault == "failed_aggregate":
        jobs[-1]["conclusion"] = "failure"
    result = run_gate(tmp_path, data)
    assert result.returncode != 0


def test_recheck_blocks_changed_base_and_retries(tmp_path):
    data = fixture()
    first = run_gate(tmp_path, data)
    assert first.returncode == 0, first.stderr
    previous = first.stdout.strip()
    assert run_gate(tmp_path, data, previous=previous).stdout.strip() == previous
    data["/pulls/5"]["base"]["sha"] = "d" * 40
    assert run_gate(tmp_path, data, previous=previous).stdout.strip() != previous
    data = fixture()
    key = f"/actions/workflows/test.yml/runs?event=pull_request&head_sha={HEAD}&per_page=100"
    retry = copy.deepcopy(data[key][0]["workflow_runs"][0])
    retry.update(id=11, run_number=11, status="in_progress", conclusion=None)
    data[key][0]["workflow_runs"].append(retry)
    assert run_gate(tmp_path, data, previous=previous).returncode != 0


@pytest.mark.parametrize("conclusion", ["neutral", "skipped"])
def test_other_producer_optional_success_states(tmp_path, conclusion):
    data = fixture()
    data[f"/commits/{HEAD}/check-runs?filter=latest&per_page=100"][0]["check_runs"] = [
        {"id": 999, "status": "completed", "conclusion": conclusion}
    ]
    assert run_gate(tmp_path, data).returncode == 0


def test_recheck_rejects_neutral_trusted_check(tmp_path):
    data = fixture()
    previous = run_gate(tmp_path, data).stdout.strip()
    data[f"/commits/{HEAD}/check-runs?filter=latest&per_page=100"][0]["check_runs"] = [
        {"id": 1000, "status": "completed", "conclusion": "neutral"}
    ]
    assert run_gate(tmp_path, data, previous=previous).returncode != 0
