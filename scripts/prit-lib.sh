#!/usr/bin/env bash
# Shared helpers for the prit-*.sh scripts.
#
# Run me when: never directly. The prit-*.sh scripts source it.
#
# Each helper prints one value or stops the caller with a clear error.

die() {
  echo "prit: $*" >&2
  exit 1
}

need_gh() {
  command -v gh >/dev/null 2>&1 || die "the gh command is not installed or not on PATH"
}

in_repo() {
  git rev-parse --is-inside-work-tree >/dev/null 2>&1 || die "not inside a Git work tree"
}

current_branch() {
  git symbolic-ref --quiet --short HEAD || die "detached HEAD: check out a branch first"
}

# Default branch: origin/HEAD first, then the host, then main or master.
default_branch() {
  local ref b
  if ref=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null); then
    echo "${ref#origin/}"
    return 0
  fi
  if command -v gh >/dev/null 2>&1; then
    ref=$(gh api 'repos/{owner}/{repo}' --jq .default_branch 2>/dev/null || true)
    if [ -n "$ref" ]; then
      echo "$ref"
      return 0
    fi
  fi
  for b in main master; do
    if git show-ref --verify --quiet "refs/remotes/origin/$b"; then
      echo "$b"
      return 0
    fi
  done
  die "cannot find the default branch"
}

# Stop when the current branch is the default branch (never work or merge from it).
require_work_branch() {
  local branch def
  branch=$(current_branch)
  def=$(default_branch)
  [ "$branch" != "$def" ] || die "you are on the default branch '$def'. Create a branch first."
}

# Path of the main work tree (the first entry in the list).
primary_worktree() {
  git worktree list --porcelain | sed -n '1s/^worktree //p'
}

# True when this work tree is a linked work tree (not the main one).
is_linked_worktree() {
  [ "$(git rev-parse --git-dir)" != "$(git rev-parse --git-common-dir)" ]
}

# All host calls use the REST API (gh api). The GraphQL API behind "gh pr ..." has had outages
# while REST kept working. The {owner} and {repo} placeholders come from the git remote.

# Number of the open PR for a branch, or nothing.
open_pr_number() {
  gh api "repos/{owner}/{repo}/pulls?head={owner}:$1&state=open" --jq '.[0].number // empty'
}

# Number of a merged PR for a branch, or nothing.
merged_pr_number() {
  gh api "repos/{owner}/{repo}/pulls?head={owner}:$1&state=closed&per_page=100" \
    --jq '[.[] | select(.merged_at != null)][0].number // empty'
}

# Print the URL of a PR.
pr_url() {
  gh api "repos/{owner}/{repo}/pulls/$1" --jq .html_url
}

# Verify the current PR candidate and return a stable snapshot for a second check.
# The embedded verifier keeps downloaded job logs out of the terminal and repository.
require_pr_ci() {
  python3 - "$1" "$2" "${3:-}" <<'PY'
import json
import re
import subprocess
import sys

number, expected_head, previous = sys.argv[1:]
root = "repos/{owner}/{repo}"


def api(path, *, pages=False, raw=False):
    args = ["gh", "api"]
    if pages:
        args += ["--paginate", "--slurp"]
    if raw:
        args += ["--allow-escape-sequences"]
    result = subprocess.run(args + [root + path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return result.stdout.decode("utf-8") if raw else json.loads(result.stdout)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pages(path, key):
    result = api(path, pages=True)
    require(isinstance(result, list), "invalid paginated response")
    return [item for page in result for item in page[key]]


def checkout(job_id, candidate, step):
    log = api(f"/actions/jobs/{job_id}/logs", raw=True)
    # GitHub prefixes each line with a timestamp. The command and result must be adjacent.
    raw_lines = log.splitlines()
    lines = [re.sub(r"^\d{4}-\d\d-\d\dT\S+Z ", "", line) for line in raw_lines]
    marker = "[command]/usr/bin/git log -1 --format=%H"
    indices = [index for index, line in enumerate(lines) if line == marker]
    group = "##[group]Run actions/checkout@11d5960a326750d5838078e36cf38b85af677262"
    require(len(indices) == 1 and lines.count(group) == 1, "checkout trace is missing or ambiguous")
    index = indices[0]
    require(lines.index(group) < index and index + 1 < len(lines) and lines[index + 1] == candidate,
            "checkout did not prove the current candidate")
    for raw_line in raw_lines[index:index + 2]:
        timestamp = re.match(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?Z ", raw_line)
        require(timestamp is not None and step["started_at"][:19] <= timestamp.group(1) <= step["completed_at"][:19],
                "checkout trace is outside the checkout step")


try:
    pr = api(f"/pulls/{number}")
    head = pr["head"]["sha"]
    base = pr["base"]["sha"]
    candidate = pr["merge_commit_sha"]
    require(pr["state"] == "open" and pr["mergeable"] is True, "PR is not open and mergeable")
    require(head == expected_head, "local and PR heads differ")
    require(all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{40}", x) for x in (head, base, candidate)),
            "PR candidate is unavailable")
    proof = [number, head, base, candidate]
    prior = json.loads(previous) if previous else None
    trusted_ids = set()
    for workflow, required in (("test.yml", "test"), ("context.yml", "context")):
        runs = pages(f"/actions/workflows/{workflow}/runs?event=pull_request&head_sha={head}&per_page=100", "workflow_runs")
        runs = [run for run in runs if run.get("event") == "pull_request" and run.get("head_sha") == head
                and run.get("head_branch") == pr["head"]["ref"]
                and run.get("head_repository", {}).get("id") == pr["head"]["repo"]["id"]
                and run.get("repository", {}).get("id") == pr["base"]["repo"]["id"]
                and (not run.get("pull_requests") or any(p["number"] == int(number) for p in run["pull_requests"]))]
        require(bool(runs), f"no current {workflow} run")
        run = max(runs, key=lambda item: (item["run_number"], item["id"]))
        require(run.get("path") == f".github/workflows/{workflow}", "unexpected workflow path")
        require(run["status"] == "completed" and run["conclusion"] == "success", "workflow is not successful")
        run_id, attempt, suite = run["id"], run["run_attempt"], run["check_suite_id"]
        if prior is not None:
            old = next(item for item in prior[4:6] if item[0] == workflow)
            require(old[1:4] == [run_id, attempt, suite], "workflow run or attempt changed")
            proof.append(old)
            trusted_ids.update(old[4])
            continue
        jobs = pages(f"/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100", "jobs")
        names = [job["name"] for job in jobs]
        if workflow == "test.yml":
            common = {"prepare", "controls", "test"}
            valid = [common | {f"shard ({i})" for i in range(count)} for count in (2, 4)]
            require(len(names) == len(set(names)) and set(names) in valid, "missing or unexpected test jobs")
        else:
            require(names == [required], "missing or unexpected context job")
        for job in jobs:
            require(job["run_id"] == run_id and job["run_attempt"] == attempt and job["head_sha"] == head,
                    "job identity mismatch")
            require(job["status"] == "completed" and job["conclusion"] == "success", "job did not succeed")
            checkout_steps = [step for step in job["steps"] if step["name"] ==
                              "Run actions/checkout@11d5960a326750d5838078e36cf38b85af677262"]
            require(len(checkout_steps) == 1 and checkout_steps[0]["status"] == "completed"
                    and checkout_steps[0]["conclusion"] == "success", "checkout step did not succeed")
            check = api(f"/check-runs/{job['id']}")
            require(check["id"] == job["id"] and check["name"] == job["name"]
                    and check["check_suite"]["id"] == suite and check["app"]["slug"] == "github-actions"
                    and check["head_sha"] == head
                    and check["status"] == "completed" and check["conclusion"] == "success",
                    "job check identity or result mismatch")
            checkout(job["id"], candidate, checkout_steps[0])
            trusted_ids.add(job["id"])
        proof.append([workflow, run_id, attempt, suite, sorted(job["id"] for job in jobs)])

    # Keep all other current check producers and commit statuses in force.
    for sha in sorted({head, candidate}):
        checks = pages(f"/commits/{sha}/check-runs?filter=latest&per_page=100", "check_runs")
        for check in checks:
            if check["id"] in trusted_ids:
                require(check["status"] == "completed" and check["conclusion"] == "success",
                        "trusted current check is not successful")
            else:
                require(check["status"] == "completed" and check["conclusion"] in ("success", "neutral", "skipped"),
                        "another current check is not successful")
        status = api(f"/commits/{sha}/status?per_page=100")
        require(status["total_count"] == 0 or status["state"] == "success", "commit status is not successful")
        proof.append([sha, sorted((c["id"], c["status"], c["conclusion"]) for c in checks), status["state"]])
    final_pr = api(f"/pulls/{number}")
    require(final_pr["state"] == "open" and final_pr["mergeable"] is True
            and final_pr["head"]["sha"] == head and final_pr["base"]["sha"] == base
            and final_pr["merge_commit_sha"] == candidate, "PR candidate changed during verification")
    print(json.dumps(proof, sort_keys=True, separators=(",", ":")))
except (KeyError, TypeError, ValueError, IndexError, subprocess.SubprocessError, OSError) as error:
    print(f"prit: cannot verify PR CI: {error}", file=sys.stderr)
    sys.exit(1)
PY
}

# Head commits of the merged PRs of a branch, one per line.
merged_pr_head_shas() {
  gh api "repos/{owner}/{repo}/pulls?head={owner}:$1&state=closed&per_page=100" \
    --jq '.[] | select(.merged_at != null) | .head.sha'
}

# Path of the work tree where a branch is checked out, or nothing.
branch_checkout_path() {
  git worktree list --porcelain | awk -v b="refs/heads/$1" '/^worktree /{p=substr($0,10)} $0=="branch " b {print p}'
}

# Succeeds when a branch is finished and safe to delete: it is not the default branch, no PR is open
# for it, and every copy of it (remote and local) is either the head commit of a merged PR or already
# inside the default branch. A copy with newer commits than its merged PR is not finished.
# A branch that sits exactly at the tip of the default branch has no proof of merge, so it is kept.
branch_is_done() {
  local b=$1 def=$2 shas ref tip found=0
  [ "$b" != "$def" ] || return 1
  [ -z "$(open_pr_number "$b")" ] || return 1
  shas=$(merged_pr_head_shas "$b")
  for ref in "refs/remotes/origin/$b" "refs/heads/$b"; do
    git show-ref --verify --quiet "$ref" || continue
    found=1
    tip=$(git rev-parse "$ref")
    if [ -n "$shas" ] && printf '%s\n' "$shas" | grep -qx "$tip"; then continue; fi
    [ "$tip" != "$(git rev-parse "origin/$def")" ] || return 1
    git merge-base --is-ancestor "$tip" "origin/$def" 2>/dev/null || return 1
  done
  [ "$found" -eq 1 ]
}
